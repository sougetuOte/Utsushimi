"""画面：会話の窓・キャラ作りの画面・トレイ（design.md §3）。画面のスレッドだけで動き、核とは値だけをやり取りする。"""
import html
import json
import logging

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon, QPainter, QPixmap, QTextCharFormat, QTextCursor
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog, QFrame, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QMenu, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QRadioButton,
                               QScrollArea, QStackedWidget, QSystemTrayIcon, QTableWidget, QTableWidgetItem, QTextEdit,
                               QVBoxLayout, QWidget)

from . import DATA
from .memory import FACT_ITEM, FACT_VALUE

log = logging.getLogger("utsushimi")

EDGE = 8  # 外周の縁（ヘリ）。ここを押すと突っつきになる（保護指定1）
SETTLE = 1000  # 窓が動かなくなってから、位置を残すまでのミリ秒
WINDOW_FILE = DATA / "window.json"  # 最前面と窓の位置。主人の設定（config.toml）は本体が書き換えない
NAMES = {"master": "あなた", "companion": "Utsushimi"}  # キャラの名前は人格を読んだら C1 に替える
METHOD_HINTS = {
    "omakase": "キーワードを2〜3個（例：元気、歴史好き、朝型）",
    "image": "ほしい相棒を自由に書いてください。名前・一人称・あなたの呼び方・性格・口調などは、"
             "書いた所をそのまま使い、書いていない所を AI が補います。",
}


class Bar(QWidget):
    """上の帯。押してドラッグすると窓が動く（BH-02）。"""

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.window().windowHandle().startSystemMove()


class ChatWindow(QWidget):
    def __init__(self, core):
        super().__init__()
        self.core = core
        self.busy = False
        self.names = dict(NAMES)
        self.topmost = False
        self.setWindowTitle("Utsushimi")
        # 枠なし、タスクバーに出さない（Qt のツール窓。入口はトレイ。BH-03）
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.resize(570, 390)
        self.setObjectName("chat")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(
            "#chat{background:#2b2b33;} QLabel{color:#ddd;}"
            "QTextEdit,QLineEdit{background:#1f1f25;color:#eee;border:1px solid #444;}"
            "QPushButton{background:#3a3a45;color:#eee;border:1px solid #555;padding:2px 8px;}"
            "#proposal{background:#33333d;border:1px solid #7aa2f7;}")

        root = QVBoxLayout(self)
        root.setContentsMargins(EDGE + 4, EDGE, EDGE + 4, EDGE + 4)
        self.bar = bar = Bar()
        row = QHBoxLayout(bar)
        row.setContentsMargins(4, 0, 0, 0)
        row.addWidget(QLabel("Utsushimi"), 1)
        close = QPushButton("×")
        close.setFixedSize(24, 24)
        close.clicked.connect(lambda: self.hide_window("close"))
        row.addWidget(close)
        root.addWidget(bar)

        self.transcript = QTextEdit(readOnly=True)
        self.transcript.setFocusPolicy(Qt.NoFocus)
        root.addWidget(self.transcript, 1)
        # 帯の出入りや窓の大きさで欄の高さが変わっても、末尾を見ていたなら末尾を見せ続ける
        self.at_end = True
        scroll = self.transcript.verticalScrollBar()
        scroll.valueChanged.connect(self.on_scrolled)
        scroll.rangeChanged.connect(lambda: self.at_end and self.to_end())
        root.addWidget(self._proposal_band())

        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.returnPressed.connect(self.send)
        row.addWidget(self.input, 1)
        self.send_button = QPushButton("送信")
        self.send_button.clicked.connect(self.send)
        row.addWidget(self.send_button)
        root.addLayout(row)

        s = core.signals
        s.loaded.connect(self.on_loaded)
        s.said.connect(self.append_line)
        s.reply_started.connect(self.on_reply_started)
        s.reply_text.connect(self.on_reply_text)
        s.reply_done.connect(self.on_reply_done)
        s.reply_failed.connect(self.on_reply_failed)
        s.notice.connect(self.append_notice)
        s.proposal.connect(self.on_proposal)
        s.proposal_decided.connect(self.band.hide)
        self.facts = FactsWindow(self, core)

        self.settle = QTimer(self, singleShot=True, interval=SETTLE)
        self.settle.timeout.connect(self.save_position)
        self.saved = None  # 最後に残した（または戻した）位置
        self.restore_state()

    # ── 突っつき（保護指定1。BH-05） ──

    def mousePressEvent(self, e):
        """子の部品が受けなかった押下だけが届く。縁なら、どの辺かと一緒に核へ渡す（角は上下の辺に数える）。"""
        x, y = int(e.position().x()), int(e.position().y())
        side = ("top" if y < EDGE else "bottom" if y >= self.height() - EDGE else
                "left" if x < EDGE else "right" if x >= self.width() - EDGE else None)
        if side and e.button() == Qt.LeftButton:
            self.core.poke(x, y, side)

    # ── 最前面と窓の位置（BH-02・B-11） ──

    def restore_state(self):
        """前の起動の最前面と位置に戻す。無ければ既定で始め、読めなければ既定で始めて知らせをログに残す。"""
        if not WINDOW_FILE.exists():
            return
        try:
            state = json.loads(WINDOW_FILE.read_text(encoding="utf-8"))
            topmost, pos = bool(state["topmost"]), QPoint(state["x"], state["y"])
        except (OSError, ValueError, KeyError, TypeError, OverflowError) as e:
            log.warning("window state invalid reason=%s", type(e).__name__)
            return
        if topmost:
            self.topmost = True
            self.setWindowFlag(Qt.WindowStaysOnTopHint)
            self.facts.set_topmost(True)
            log.info("topmost on via=start")
        self.saved = self.on_screen(pos)
        self.move(self.saved)
        log.info("position restored x=%d y=%d moved=%s", self.saved.x(), self.saved.y(),
                 "no" if self.saved == pos else "yes")

    def on_screen(self, pos):
        """上の帯の中央がどの画面の作業領域にも無ければ、いちばん近い画面の中に全体が入る位置を返す。あれば pos のまま。"""
        grip = pos + QPoint(self.width() // 2, EDGE + self.bar.sizeHint().height() // 2)
        areas = [s.availableGeometry() for s in QGuiApplication.screens()]
        if any(a.contains(grip) for a in areas):
            return pos

        def inside(a, size=QRect(0, 0, 1, 1)):  # 領域 a の中で、大きさ size の物がいちばん近くに収まる位置
            return QPoint(max(a.left(), min(pos.x(), a.left() + a.width() - size.width())),
                          max(a.top(), min(pos.y(), a.top() + a.height() - size.height())))

        # 表示の倍率が 1.25 などのとき、実の画素への丸めで右と下が1画素はみ出すので、1だけ余らせる
        return inside(min(areas, key=lambda a: (inside(a) - pos).manhattanLength()), self.rect().adjusted(0, 0, 1, 1))

    def moveEvent(self, e):
        self.settle.start()

    def save_position(self):
        if self.pos() != self.saved:
            self.save_state()
            self.saved = self.pos()
            log.info("position saved x=%d y=%d", self.x(), self.y())

    def save_state(self):
        WINDOW_FILE.write_text(json.dumps({"topmost": self.topmost, "x": self.x(), "y": self.y()}), encoding="utf-8")

    def set_topmost(self, on):
        """トレイの「最前面」。窓の側の旗だけを替える（部品の setWindowFlag は、出ている窓をいったん隠す）。"""
        self.topmost = on
        self.windowHandle().setFlag(Qt.WindowStaysOnTopHint, on)
        self.facts.set_topmost(on)
        log.info("topmost %s via=tray", "on" if on else "off")
        self.save_state()

    # ── 窓の出し入れ ──

    def closeEvent(self, e):  # Alt+F4 も隠すだけ。終了はトレイから
        e.ignore()
        self.hide_window("close")

    def hide_window(self, via):
        self.hide()
        log.info("hide via=%s", via)

    def show_window(self, via):
        if via == "startup":  # サインインで立ち上がった：主人の入力先を奪わない（D20）
            self.setAttribute(Qt.WA_ShowWithoutActivating, True)
            self.show()
            self.setAttribute(Qt.WA_ShowWithoutActivating, False)
        else:
            self.show()
            self.raise_()
            self.activateWindow()
        self.input.setFocus()
        log.info("show via=%s", via)

    # ── 関係の変化の提案の帯（BH-22。design.md §4.5） ──

    def _proposal_band(self):
        """欄と入力行の間に出す帯。押さなくても会話は続けられ、ボタンを押しても入力行から入力先を奪わない。"""
        self.band = QFrame(objectName="proposal")
        col = QVBoxLayout(self.band)
        col.setContentsMargins(8, 6, 8, 6)
        self.band_title = QLabel()
        self.band_title.setStyleSheet("color:#7aa2f7;")
        col.addWidget(self.band_title)
        self.band_body = QLabel(wordWrap=True, textFormat=Qt.PlainText)
        col.addWidget(self.band_body)
        row = QHBoxLayout()
        row.addStretch(1)
        for label, approve in (("承認", True), ("見送る", False)):
            button = QPushButton(label)
            button.setFocusPolicy(Qt.TabFocus)
            button.clicked.connect(lambda _=False, approve=approve: self.core.decide(*self.proposed, approve))
            row.addWidget(button)
        col.addLayout(row)
        self.band.hide()
        return self.band

    def on_proposal(self, epoch, proposal, body):
        self.proposed = epoch, proposal
        self.band_title.setText(f"{self.names['companion']}から：自分が変わってきたと感じたこと")
        self.band_body.setText(body)
        self.band.show()

    # ── 会話 ──

    def send(self):
        text = self.input.text().strip()
        if not text or self.busy:
            return
        self.input.clear()
        self.busy = True
        self.send_button.setEnabled(False)
        self.to_end()
        self.core.submit(text)

    def add(self, write):
        """欄の末尾に足す。足す前に末尾が見えていたときだけ追い、主人が上を読んでいる間は動かさない。"""
        bar = self.transcript.verticalScrollBar()
        # 窓を最初に出したとき、Qt は文書の余白の分だけ末尾の手前で止まる。そこも末尾とみなす
        at_end = bar.value() >= bar.maximum() - self.transcript.document().documentMargin()
        write()
        if at_end:
            self.to_end()

    def on_scrolled(self, value):
        self.at_end = value >= self.transcript.verticalScrollBar().maximum() - self.transcript.document().documentMargin()

    def to_end(self):
        bar = self.transcript.verticalScrollBar()
        bar.setValue(bar.maximum())

    def append_line(self, speaker, body):
        last = self.transcript.document().lastBlock()
        if last.text() == f"{self.names['companion']}：":  # 1文字も届かないうちに取り消した反応や挨拶は、名前だけの行を残さない
            cursor = QTextCursor(last)
            cursor.select(QTextCursor.BlockUnderCursor)
            cursor.removeSelectedText()
        self.add(lambda: self.transcript.append(f"{self.names[speaker]}：{body}"))

    def append_notice(self, text):
        """本アプリからの知らせ。キャラの発言と見分けられるよう、名前を付けずに色を変えて1行で出す。"""
        self.add(lambda: self.transcript.append(
            f'<span style="color:#e0af68;">【お知らせ】{html.escape(text)}</span>'))
        # 次に足す行が知らせの色を継がないように、文字の体裁を戻す
        self.transcript.setCurrentCharFormat(QTextCharFormat())

    def on_loaded(self, name, rows):
        """キャラの発言を並べる。戻したとき（T10）は、前のキャラの発言を消してから並べる。"""
        self.names["companion"] = name
        self.band.hide()  # 前のキャラの提案
        self.transcript.clear()
        self.on_reply_done()  # 入れ替えで取り消した返事の待ちを解く
        for speaker, body in rows:
            self.append_line(speaker, body)

    def on_reply_started(self):
        self.add(lambda: self.transcript.append(f"{self.names['companion']}："))

    def on_reply_text(self, text):
        cursor = QTextCursor(self.transcript.document())
        cursor.movePosition(QTextCursor.End)
        self.add(lambda: cursor.insertText(text))

    def on_reply_done(self):
        self.busy = False
        self.send_button.setEnabled(True)

    def on_reply_failed(self, reason):
        self.on_reply_text(f"（うまく返せなかった：{reason}）")
        self.on_reply_done()


class FactsWindow(QDialog):
    """「自分について…」の小窓（BH-20）：相棒が覚えている主人のことを見て、足し、直し、外す。出したまま会話を続けられる。

    最前面は会話の窓に合わせる（会話の窓の後ろに隠れないように）。中身は核から届いた一覧だけを出す。
    """
    SOURCES = {"master": "あなたが書いた", "conversation": "会話から"}

    def __init__(self, win, core):
        super().__init__(win)
        self.core = core
        self.epoch = 0
        self.setWindowTitle("Utsushimi：自分について")
        self.resize(560, 420)
        self.setObjectName("facts")
        self.setStyleSheet(
            "#facts{background:#2b2b33;}"
            "QTableWidget{background:#1f1f25;color:#eee;border:1px solid #444;gridline-color:#444;}"
            "QTableWidget::item:selected{background:#3d4a6b;color:#eee;}"
            "QHeaderView::section{background:#3a3a45;color:#ddd;border:1px solid #444;padding:2px 6px;}"
            "QTableCornerButton::section{background:#3a3a45;}")
        col = QVBoxLayout(self)
        col.addWidget(QLabel("相棒が覚えている、あなたのことです。行を選ぶと、下の入力行に写ります。\n"
                             "「外す」と一覧から消え、相棒に渡らなくなります（会話の記録・変更の履歴・写しには残ります）。", wordWrap=True))
        self.table = QTableWidget(0, 3)
        self.table.setAccessibleName("覚えていることの一覧")
        self.table.setHorizontalHeaderLabels(["項目", "値", "出どころ"])
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 150)
        self.table.setColumnWidth(2, 110)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.itemSelectionChanged.connect(self.on_selected)
        col.addWidget(self.table, 1)
        self.empty = QLabel("まだ何も覚えていません。")
        col.addWidget(self.empty)
        row = QHBoxLayout()
        self.item, self.value = QLineEdit(), QLineEdit()
        for edit, name, stretch in ((self.item, "項目", 1), (self.value, "値", 2)):
            edit.setAccessibleName(f"自分についての{name}")
            edit.setPlaceholderText(name)
            edit.returnPressed.connect(self.put)
            row.addWidget(edit, stretch)
        col.addLayout(row)
        self.error = QLabel(wordWrap=True)
        self.error.setStyleSheet("color:#f7768e;")
        self.error.hide()
        col.addWidget(self.error)
        row = QHBoxLayout()
        for label, job in (("足す／直す", self.put), ("外す", self.remove)):
            button = QPushButton(label, autoDefault=False)
            button.clicked.connect(job)
            row.addWidget(button)
        row.addStretch(1)
        close = QPushButton("閉じる", autoDefault=False)
        close.clicked.connect(self.hide)
        row.addWidget(close)
        col.addLayout(row)
        core.signals.facts.connect(self.on_facts)
        core.signals.facts_close.connect(self.hide)

    def set_topmost(self, on):
        if self.windowHandle():
            self.windowHandle().setFlag(Qt.WindowStaysOnTopHint, on)
        else:  # まだ1度も出していない
            self.setWindowFlag(Qt.WindowStaysOnTopHint, on)

    def on_facts(self, epoch, facts, show):
        """一覧を並べ直す。選んでいた項目は選んだままにし、入力行の書きかけには触れない。"""
        self.epoch = epoch
        chosen = None if show else self.chosen()
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setCurrentItem(None)
        self.table.setRowCount(len(facts))
        for row, (item, value, source) in enumerate(facts):
            for column, text in enumerate((item, value, self.SOURCES[source])):
                self.table.setItem(row, column, QTableWidgetItem(text))
            if item == chosen:
                self.table.selectRow(row)
        self.table.blockSignals(False)
        self.empty.setVisible(not facts)
        if show:
            self.item.clear()
            self.value.clear()
            self.error.hide()
            self.show()
            self.raise_()
            self.activateWindow()
            self.item.setFocus()

    def chosen(self):
        """一覧で選んでいる項目。選んでいなければ None。"""
        rows = self.table.selectionModel().selectedRows()
        return self.table.item(rows[0].row(), 0).text() if rows else None

    def on_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if rows:
            self.item.setText(self.table.item(rows[0].row(), 0).text())
            self.value.setText(self.table.item(rows[0].row(), 1).text())
            self.error.hide()

    def put(self):
        item, value = self.item.text().strip(), self.value.text().strip()
        if not item or not value:
            self.show_error("項目と値の両方を入れてください。")
        elif len(item) > FACT_ITEM or len(value) > FACT_VALUE:
            self.show_error(f"項目は{FACT_ITEM}字、値は{FACT_VALUE}字までです（今は項目 {len(item)}字、値 {len(value)}字）。")
        else:
            self.core.set_fact(self.epoch, item, value)
            self.done_with_row()

    def remove(self):
        item = self.chosen()
        if item is None:
            self.show_error("外す項目を、一覧から選んでください。")
        else:
            self.core.remove_fact(self.epoch, item)
            self.done_with_row()

    def done_with_row(self):
        self.table.clearSelection()
        self.item.clear()
        self.value.clear()
        self.error.hide()

    def show_error(self, text):
        self.error.setText(text)
        self.error.show()


class CreationWindow(QWidget):
    """キャラ作りの画面（design.md §3・§4.3。BH-06〜BH-09・BH-42）。人格が無いとき、会話の窓の代わりに出る。

    枠のある普通の窓で、閉じるとアプリが終わる。確定したら隠れ、同じプロセスのまま会話の窓に替わる。
    場面は 0 方式と入力 → 1 経過 → 2 候補 → 3 お試し。
    """

    def __init__(self, core):
        super().__init__()
        self.core = core
        self.done = False
        self.name = ""
        self.trial_busy = False
        self.setWindowTitle("Utsushimi：キャラ作り")
        self.resize(640, 560)
        self.setObjectName("creation")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(
            "#creation{background:#2b2b33;} QLabel,QRadioButton{color:#ddd;}"
            "QTextEdit,QLineEdit,QPlainTextEdit{background:#1f1f25;color:#eee;border:1px solid #444;}"
            "QPushButton{background:#3a3a45;color:#eee;border:1px solid #555;padding:4px 10px;}"
            "QPushButton:disabled{color:#777;} #card{border:1px solid #555;}"
            "QScrollArea,#cards{background:transparent;border:none;}")
        self.pages = QStackedWidget()
        QVBoxLayout(self).addWidget(self.pages)
        for page in (self._input_page(), self._progress_page(), self._candidates_page(), self._trial_page()):
            self.pages.addWidget(page)

        s = core.signals
        s.creation_show.connect(self.show_window)
        s.creation_stage.connect(self.on_stage)
        s.creation_candidates.connect(self.on_candidates)
        s.creation_trial.connect(self.on_trial)
        s.creation_failed.connect(self.on_failed)
        s.trial_said.connect(lambda text: self.trial.append(f"あなた：{text}"))
        s.trial_started.connect(lambda: self.trial.append(f"{self.name}："))
        s.trial_text.connect(self.on_trial_text)
        s.trial_done.connect(lambda: self.set_trial_busy(False))
        s.trial_failed.connect(self.on_trial_failed)
        s.notice.connect(lambda text: self.isVisible() and self.show_error(text))  # 戻すのをやめた（T10）

    # ── 場面 ──

    def _input_page(self):
        page = QWidget()
        col = QVBoxLayout(page)
        col.addWidget(QLabel("あなたの相棒を生みます。作り方を選んでください。"))
        self.omakase = QRadioButton("おまかせ：キーワードから、AI が調べながら候補を3体考えます")
        self.image = QRadioButton("既存イメージ：ほしい相棒を自由に書くと、AI が整えて足りない所を補います")
        self.omakase.setChecked(True)
        for button in (self.omakase, self.image):
            button.toggled.connect(self.on_method)
            col.addWidget(button)
        self.text = QPlainTextEdit()
        self.text.setAccessibleName("入力")
        col.addWidget(self.text, 1)
        self.error = QLabel(wordWrap=True)
        self.error.setStyleSheet("color:#f7768e;")
        self.error.hide()
        col.addWidget(self.error)
        row = QHBoxLayout()
        restore = QPushButton("しまったキャラから戻す…")
        restore.setToolTip("新しいキャラを作らずに、しまったキャラか写しに戻ります")
        restore.clicked.connect(self.core.list_entries)
        row.addWidget(restore)
        row.addStretch(1)
        make = QPushButton("作る")
        make.clicked.connect(self.make)
        row.addWidget(make)
        col.addLayout(row)
        self.on_method()
        return page

    def _progress_page(self):
        page = QWidget()
        col = QVBoxLayout(page)
        col.addStretch(1)
        self.stage = QLabel(alignment=Qt.AlignCenter, wordWrap=True)
        col.addWidget(self.stage)
        bar = QProgressBar(textVisible=False)
        bar.setRange(0, 0)  # 終わりの見えない待ち
        col.addWidget(bar)
        col.addStretch(1)
        return page

    def _candidates_page(self):
        page = QWidget()
        col = QVBoxLayout(page)
        col.addWidget(QLabel("候補です。話してみたい子を選んでください。"))
        holder = QWidget(objectName="cards")
        self.cards = QVBoxLayout(holder)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setWidget(holder)
        col.addWidget(scroll, 1)
        row = QHBoxLayout()
        row.addWidget(QLabel("どの子も違うと感じたら、同じ入力のまま連想から作り直せます。", wordWrap=True), 1)
        redo = QPushButton("作り直す")
        redo.clicked.connect(self.redo)
        row.addWidget(redo)
        col.addLayout(row)
        return page

    def _trial_page(self):
        page = QWidget()
        col = QVBoxLayout(page)
        self.trial_title = QLabel()
        self.trial_title.setStyleSheet("font-size:13pt;")
        col.addWidget(self.trial_title)
        col.addWidget(QLabel("確定すると、この子があなたの相棒になります。確定した後の根っこは、AI には書き換えられません。",
                             wordWrap=True))
        self.trial = QTextEdit(readOnly=True)
        self.trial.setFocusPolicy(Qt.NoFocus)
        col.addWidget(self.trial, 1)
        row = QHBoxLayout()
        self.trial_input = QLineEdit()
        self.trial_input.setAccessibleName("お試しの入力")
        self.trial_input.returnPressed.connect(self.trial_send)
        row.addWidget(self.trial_input, 1)
        self.send_button = QPushButton("送信")
        self.send_button.clicked.connect(self.trial_send)
        row.addWidget(self.send_button)
        col.addLayout(row)
        row = QHBoxLayout()
        self.back_button = QPushButton("やり直す")
        self.back_button.setToolTip("候補の並びに戻ります")
        self.back_button.clicked.connect(self.core.back)
        row.addWidget(self.back_button)
        row.addStretch(1)
        self.confirm_button = QPushButton("確定")
        self.confirm_button.clicked.connect(self.confirm)
        row.addWidget(self.confirm_button)
        col.addLayout(row)
        return page

    # ── 窓の出し入れ ──

    def show_window(self):
        self.done = False  # 作り直しで2回目に出たときも、閉じたら終わる
        self.text.clear()
        self.error.hide()
        self.pages.setCurrentIndex(0)
        self.show()
        self.raise_()
        self.activateWindow()
        self.text.setFocus()
        log.info("creation show")

    def finish(self):
        """確定した（または戻した）。閉じても終わらないようにしてから隠す。"""
        self.done = True
        self.hide()

    def closeEvent(self, e):
        if not self.done:
            self.core.shutdown("creation_close")
        e.accept()

    # ── 主人の操作と、核からの知らせ ──

    def method(self):
        return "omakase" if self.omakase.isChecked() else "image"

    def on_method(self):
        self.text.setPlaceholderText(METHOD_HINTS[self.method()])
        # Qt は案内を出す／消すが替わるときにしか描き直さない。案内を出したまま文だけ替えたので、ここで描き直す
        self.text.viewport().update()

    def make(self):
        text = self.text.toPlainText().strip()
        if not text:
            self.show_error("キーワードか記述を入れてください。")
            return
        self.error.hide()
        self.on_stage("始めています…")
        self.core.create(self.method(), text)

    def show_error(self, text):
        self.error.setText(text)
        self.error.show()

    def on_stage(self, text):
        self.stage.setText(text)
        self.pages.setCurrentIndex(1)

    def on_failed(self, reason):
        """生成の途中で失敗した。入れた言葉は残したまま、入力の画面へ戻す。"""
        self.show_error(f"うまく作れませんでした（{reason}）。入力を見直して、もう一度「作る」を押してください。")
        self.pages.setCurrentIndex(0)

    def on_candidates(self, candidates):
        while self.cards.count():
            item = self.cards.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for i, (name, statement) in enumerate(candidates):
            card = QFrame(objectName="card")
            col = QVBoxLayout(card)
            title = QLabel(name)
            title.setStyleSheet("font-size:15pt;")
            col.addWidget(title)
            col.addWidget(QLabel(statement, wordWrap=True))
            row = QHBoxLayout()
            row.addStretch(1)
            talk = QPushButton("この子と話してみる")
            talk.setAccessibleName(f"候補{i + 1}と話してみる")
            talk.clicked.connect(lambda _=False, i=i: self.pick(i))
            row.addWidget(talk)
            col.addLayout(row)
            self.cards.addWidget(card)
        self.cards.addStretch(1)
        self.pages.setCurrentIndex(2)

    def pick(self, index):
        self.on_stage("用意しています…")
        self.core.pick(index)

    def redo(self):
        self.on_stage("作り直しています…")
        self.core.redo()

    def on_trial(self, name):
        self.name = name
        self.trial_title.setText(f"{name}と、お試しで話す")
        self.trial.clear()
        self.trial_input.clear()
        self.set_trial_busy(False)
        self.pages.setCurrentIndex(3)
        self.trial_input.setFocus()

    def set_trial_busy(self, busy):
        self.trial_busy = busy
        for button in (self.send_button, self.back_button, self.confirm_button):
            button.setEnabled(not busy)

    def trial_send(self):
        text = self.trial_input.text().strip()
        if not text or self.trial_busy:
            return
        self.trial_input.clear()
        self.set_trial_busy(True)
        self.core.trial_send(text)

    def on_trial_text(self, text):
        cursor = self.trial.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(text)
        self.trial.ensureCursorVisible()

    def on_trial_failed(self, reason):
        self.on_trial_text(f"（うまく返せなかった：{reason}）")
        self.set_trial_busy(False)

    def confirm(self):
        self.set_trial_busy(True)
        self.core.confirm()


def run_dialog(box):
    """小窓を出して、閉じるまで待つ。会話の窓が最前面なら、後ろに隠れて押せなくならないように小窓も最前面にする。"""
    if any(isinstance(w, ChatWindow) and w.topmost for w in QApplication.topLevelWidgets()):
        box.setWindowFlag(Qt.WindowStaysOnTopHint)
    box.exec()


def notify_persona_broken(core, lines):
    """人格のファイルが壊れている（BH-25）。閉じたら終わる。"""
    box = QMessageBox(QMessageBox.Critical, "Utsushimi", "人格のファイルが壊れているため、起動を止めます。",
                      QMessageBox.Close)
    box.setInformativeText("\n".join(lines) + f"\n\n直してから、もう一度起動してください。\n場所：{DATA / 'persona'}")
    run_dialog(box)
    core.shutdown("persona_broken")


def ask_reseal(core, kind):
    """固めた時から変わっている／まだ固めていない（BH-21）。固め直すかは主人が選ぶ。"""
    text = ("人格のファイル（core.md・style.md）が、固めた時から変わっています。" if kind == "changed"
            else "人格のファイル（core.md・style.md）は、まだ固められていません。")
    box = QMessageBox(QMessageBox.Question, "Utsushimi", text)
    box.setInformativeText("この内容で固め直すと、次の起動からは知らせません。")
    reseal = box.addButton("この内容で固め直す", QMessageBox.AcceptRole)
    box.addButton("このまま使う", QMessageBox.RejectRole)
    run_dialog(box)
    core.answer_seal(box.clickedButton() is reseal)


def ask_recreate(core, name):
    """作り直す（BH-40）：2回確かめる。既定のボタンは「やめる」で、やめたら何も変えない。"""
    steps = ((f"今のキャラ「{name}」をしまって、新しいキャラを作りますか。", f"「{name}」は消えずにしまわれ、後で戻せます。",
              "しまって作り直す"),
             ("本当に作り直しますか。", "進めると、キャラ作りの画面に替わります。", "作り直す"))
    for step, (text, info, label) in enumerate(steps, 1):
        box = QMessageBox(QMessageBox.Question, "Utsushimi", text)
        box.setInformativeText(info)
        go = box.addButton(label, QMessageBox.AcceptRole)
        cancel = box.addButton("やめる", QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        run_dialog(box)
        answer = "go" if box.clickedButton() is go else "cancel"
        log.info("recreate ask step=%d answer=%s", step, answer)
        if answer == "cancel":
            return
    core.recreate()


class RestoreDialog(QDialog):
    """戻す一覧（BH-40）：棚のキャラと写しを2つに分けて新しい順に並べる。選んで1回確かめたら、選んだ物を chosen に入れて閉じる。"""

    def __init__(self, entries):
        super().__init__()
        self.chosen = None
        self.setWindowTitle("Utsushimi：キャラを戻す")
        self.resize(560, 460)
        col = QVBoxLayout(self)
        col.addWidget(QLabel("戻すキャラを選んでください。今のキャラは消えずに棚にしまわれ、後で戻せます。", wordWrap=True))
        holder = QWidget()
        rows = QVBoxLayout(holder)
        for source, title in (("shelf", "しまったキャラ"), ("backup", "写し（自動で取ったもの）")):
            head = QLabel(title)
            head.setStyleSheet("font-weight:bold;")
            rows.addWidget(head)
            found = [e for e in entries if e["source"] == source]
            if not found:
                rows.addWidget(QLabel("（ありません）"))
            for e in found:
                rows.addLayout(self._row(e))
        rows.addStretch(1)
        scroll = QScrollArea(widgetResizable=True)
        scroll.setWidget(holder)
        col.addWidget(scroll, 1)
        row = QHBoxLayout()
        row.addStretch(1)
        cancel = QPushButton("やめる")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        col.addLayout(row)

    def _row(self, e):
        row = QHBoxLayout()
        when = "しまった日時" if e["source"] == "shelf" else "取った日時"
        if e["ok"]:
            text = f"{e['name']}　{when} {e['at']}　発言 {e['utterances']}　日記 {e['diaries']}"
        else:
            text = f"読めない　{when} {e['at']}"
        row.addWidget(QLabel(text, wordWrap=True), 1)
        button = QPushButton("戻す")
        button.setAccessibleName(f"戻す {e['source']} {e['folder']}")
        button.setEnabled(e["ok"])
        button.clicked.connect(lambda _=False, e=e: self.pick(e))
        row.addWidget(button)
        return row

    def pick(self, e):
        when = "しまった" if e["source"] == "shelf" else "写しを取った"
        box = QMessageBox(QMessageBox.Question, "Utsushimi", f"「{e['name']}」（{e['at']} に{when}もの）に戻しますか。")
        box.setInformativeText("今のキャラは消えずに棚にしまわれ、後で戻せます。")
        go = box.addButton("戻す", QMessageBox.AcceptRole)
        cancel = box.addButton("やめる", QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        run_dialog(box)
        if box.clickedButton() is go:
            self.chosen = e
            self.accept()


def choose_restore(core, entries):
    """一覧の小窓を出し、選ばれたら核に戻すよう頼む。"""
    dialog = RestoreDialog(entries)
    run_dialog(dialog)
    if dialog.chosen:
        core.restore(dialog.chosen["source"], dialog.chosen["folder"])


def make_tray(win, core):
    pm = QPixmap(32, 32)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#7aa2f7"))
    p.setPen(Qt.NoPen)
    p.drawEllipse(2, 2, 28, 28)
    p.end()

    tray = QSystemTrayIcon(QIcon(pm))
    tray.setToolTip("Utsushimi")
    menu = QMenu()
    menu.addAction(QAction("表示", menu, triggered=lambda: win.show_window("tray")))
    menu.addAction(QAction("隠す", menu, triggered=lambda: win.hide_window("tray")))
    menu.addAction(QAction("最前面", menu, checkable=True, checked=win.topmost, triggered=win.set_topmost))
    menu.addAction(QAction("自分について…", menu, triggered=core.open_facts))
    menu.addSeparator()
    # 問いはメニューが閉じてから出す（支援技術から項目を押したときも、押した側の呼び出しの中で小窓を待たない）
    menu.addAction(QAction("キャラを作り直す…", menu,
                           triggered=lambda: QTimer.singleShot(0, lambda: ask_recreate(core, win.names["companion"]))))
    menu.addAction(QAction("キャラを戻す…", menu, triggered=core.list_entries))
    menu.addSeparator()
    menu.addAction(QAction("終了", menu, triggered=lambda: core.shutdown("tray")))
    tray.setContextMenu(menu)

    def toggle(reason):
        if reason == QSystemTrayIcon.Trigger:
            win.hide_window("tray") if win.isVisible() else win.show_window("tray")

    tray.activated.connect(toggle)
    return tray
