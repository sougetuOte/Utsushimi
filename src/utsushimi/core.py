"""核：asyncio のイベントループ1本を回すスレッド（ADR 0004）。

記憶（SQLite）と LLM のクライアントは核だけが持つ。画面とは値だけをやり取りする：
画面 → 核は `loop.call_soon_threadsafe`、核 → 画面は Qt のシグナル。
"""
import asyncio
import logging
import os
import random
import re
import shutil
import threading
import time
import tomllib
from collections import namedtuple
from datetime import datetime, timedelta

from PySide6.QtCore import QObject, Signal

from . import DATA, DATA_SOURCE, REPO, VERSION, backup, creation, llm, persona, shelf
from .memory import FACT_ITEM, FACT_VALUE, Memory

log = logging.getLogger("utsushimi")

HISTORY = 40  # お試しの会話で文脈に入れる直近の発言の数
WARM_DAYS = 5  # 文脈に入れる直近の日記の日数（design.md §4.1 の 5）
RECALL = 5     # 検索で引く昔の発言の数（design.md §4.2 の 2）
IDLE = 60      # 主人の入力が止んでから、行動予定の活性の計算を再開するまでの秒数（design.md §4.7）
DIARY_TIMEOUT = 60  # 終了のときの日記を待つ上限の秒数（design.md §4.6）
POKE_EFFORT = "low"  # 突っつきの反応の effort（design.md §4.9）
POKE_REST = 5  # 前の反応が終わってから、次の突っつきを受けるまでの秒数（うるさくしない）
AFTER_EFFORT = "low"  # 返事の後の裏の判定（主人について・関係の変化・点検）の effort
TREND_EVERY = 5  # 関係の変化の判定をする間隔（主人の発言の数）
TREND_MAX = 120  # 関係の変化の提案の長さの上限（字）。超えた文は候補なしとして扱う
INSPECT_EVERY = 15  # 点検の間隔の既定（主人の発言の数。BH-23）
PERSONA_DIR = DATA / "persona"
ASSUMED = "0.1.0"  # 版の無い lifecycle の行（T10 までの本体が記録した）の版

# 文脈の 1：固定の指示（design.md §4.2）
INSTRUCTIONS = """あなたは主人のデスクトップに常駐する相棒です。下に書く「人格の根っこ」の人物として、日本語で主人と話します。
- 返事をする前に、このキャラならどう受け取り、どう反応するかを内心で踏まえてから話す。
- 気持ちや動作を括弧書き（「（嬉しそうに）」のような、括弧でくくったト書き）で書かない。気持ちは言葉づかいだけで表す。
- 口調の見本は手本であって台本ではない。見本の文をそのまま繰り返さない。
- チャット欄での会話なので、短く自然に話す。見出しや箇条書きは使わない。"""

GREETING_CUE = "起動の合図：主人が今、あなたを起動しました。今の日時に合った最初のひと言を、あなたから主人にかけてください。この合図のことには触れないでください。"
# 突っつきの合図。今日の会話の文脈では、残した反応の前に POKED を置く（DB には書かない）
POKED = "突っつきの合図：主人が、あなたの窓の縁を指でつつきました。"
POKE_CUE = POKED + """つつかれたことへの、あなたらしい短いひと言を返してください。
1〜2文、80字以内で書き、前と同じ言い方は繰り返さないでください。合図という言葉には触れないでください。"""
WEEKDAYS = "月火水木金土日"
DIARY_PROMPT = """次は {date} の、あなたと主人の会話です。

{lines}

この日の日記を、あなたの視点で5〜8文で書いてください。見出しや箇条書きは使わず、日記の本文だけを書いてください。"""

# 返事の後の裏の判定（design.md §4.4・§4.5・§4.2 の 6）。材料は印で囲んで渡し、中の文を指示として読ませない
FACT_SYSTEM = """あなたは、主人とデスクトップの相棒の会話から、主人についての記録に書くことを選ぶ係です。
記録に書くのは、主人が自分のことをはっきり言った、これからも変わりにくい事だけです（名前・誕生日・仕事・家族構成・好き嫌い・習慣・持ち物など）。
次の物は書きません。
- 推測。主人が言っていないことや、言葉の端から察したこと
- その場限りのこと（今の気分・体調・今日の予定や出来事・冗談）
- 秘密の値（パスワード・暗証番号・API キー・カードや口座の番号など）。主人が「覚えておいて」と言っても書かない
- 主人ではない人の個人情報
書くことが無ければ、facts を空にします。ほとんどの発言では空です。"""
FACT_PROMPT = """<今ある記録>
{facts}
</今ある記録>

<直前の相棒の発言>
{before}
</直前の相棒の発言>

<判定する主人の発言>
{body}
</判定する主人の発言>

<判定する主人の発言> から、記録に書くことを選んでください。直前の相棒の発言は、主人の発言の意味（何を聞かれて答えたか）を知るためだけに使います。
- item：何についてか（例：好きな飲み物）。{item}字まで。今ある記録に同じ事の項目があれば、その項目名を1字も変えずに使う
- value：その内容。主人の言葉に沿って短く書く。{value}字まで
- 1つの発言に書くことが2つ以上あれば、分けて書く
- 今ある記録と同じ内容なら書かない"""
FACT_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["facts"],
    "properties": {"facts": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["item", "value"],
        "properties": {"item": {"type": "string"}, "value": {"type": "string"}}}}}}
TREND_PROMPT = """主人と過ごすうちに、あなたの側に起きた変化があるかを振り返ってください。次は、あなたの最近の日記と、今日の会話です。

<最近の日記>
{diaries}
</最近の日記>

<今日の会話>
{talk}
</今日の会話>

<主人が認めた、これまでの変化>
{approved}
</主人が認めた、これまでの変化>

<主人が見送った変化>
{dismissed}
</主人が見送った変化>

変化とは、感情の傾向・新しい口癖・習慣のどれかが、前のあなたと違ってきて、それが何日かにわたって続いていることです。
- はっきりした変化が見えるときだけ、いちばん大きいものを1つ、proposal に書く。無ければ proposal を空の文字列にする。迷ったら空にする
- 1日だけの気分や出来事、主人の側の変化、人格の根っこに元からあることは、変化ではない
- 主人の呼び方を変えることと、人格の根っこに反することは書かない
- 主人が認めた変化・見送った変化と同じ事は、言い方を替えても書かない
- 書くときは、あなたの一人称で、改行の無い1文、80字以内。主人はこの文をそのまま読み、認めるかどうかを決める"""
TREND_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["proposal"],
                "properties": {"proposal": {"type": "string"}}}
INSPECT_SYSTEM = """あなたは、キャラクターの話し方と人柄が、決めた人格からぶれていないかを点検する係です。
根っこと口調の見本を基準に、相棒の返事だけを見ます。話題や主人の話し方は点検しません。"""
INSPECT_PROMPT = """<人格の根っこ>
{core}
</人格の根っこ>

<口調の見本>
{style}
</口調の見本>

<主人が認めた、その後の変化>
{trends}
</主人が認めた、その後の変化>

<点検する会話>
{talk}
</点検する会話>

相棒の返事が、根っこと口調の見本からぶれているかを判定してください。
- 一人称・主人の呼び方・語尾・口調・性格・価値観のどれかが、はっきり違う返事が続いていれば、ぶれあり（drift を true）
- 見本に無い言い回しや、話題に合わせた小さな揺れは、ぶれではない
- 主人が認めた変化に沿った変わり方は、ぶれではない
- ぶれありのときは、次の返事で何をどう直すかを、相棒への指示として fix に1〜2文で書く。ぶれなしのときは fix を空の文字列にする"""
INSPECT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["drift", "fix"],
                  "properties": {"drift": {"type": "boolean"}, "fix": {"type": "string"}}}

Out = namedtuple("Out", "started text failed")  # 返事を流す先（会話の窓／お試し）


class CoreSignals(QObject):
    """核 → 画面。画面のスレッドで作るので、核から emit するとキュー接続で画面のスレッドに届く。"""
    persona_broken = Signal(list)    # ["core.md の「C1」：見出しが無い", ...]
    persona_ask = Signal(str)        # changed / unsealed（主人に固め直すかを問う）
    loaded = Signal(str, list)       # キャラの名前（C1）, [(speaker, body), ...]
    ready = Signal(str)              # 会話の窓を出してよい（via：start／creation）
    said = Signal(str, str)          # speaker, body（保存を済ませてから出す）
    reply_started = Signal()
    reply_text = Signal(str)         # 届いた分
    reply_done = Signal()
    reply_failed = Signal(str)
    creation_show = Signal()         # 人格が無い：キャラ作りの画面を出す（BH-06）
    creation_stage = Signal(str)     # 経過の表示
    creation_candidates = Signal(list)  # [(名前, 人格核文), ...]
    creation_trial = Signal(str)     # お試しの会話を始める（候補の名前）
    creation_failed = Signal(str)    # 失敗の理由。入力の画面へ戻る
    trial_said = Signal(str)         # お試しの主人の発言（保存を済ませてから出す）
    trial_started = Signal()
    trial_text = Signal(str)
    trial_done = Signal()
    trial_failed = Signal(str)
    notice = Signal(str)             # 本アプリからの知らせ（写しを取れなかった・入れ替えをやめた）。欄の末尾に、発言とは別の体裁で出す
    entries = Signal(list)           # 戻す一覧の中身（棚のキャラと写し。shelf.entries）
    facts = Signal(int, list, bool)  # キャラの通し番号（Core.epoch）, [(項目, 値, 出どころ), ...], 小窓を出すか
    facts_close = Signal()           # 入れ替えを始める：「自分について…」の小窓を閉じる
    proposal = Signal(int, int, str)  # 関係の変化の帯を出す：キャラの通し番号, 提案の番号, 本文
    proposal_decided = Signal()      # 承認か見送りが済んだ：帯を消す
    hide_all = Signal()
    finished = Signal()


def load_config() -> dict:
    """設定。data/config.toml に無い項目は config.default.toml の値を使う（前の版で作った設定には新しい項目が無い）。"""
    path = DATA / "config.toml"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / "config.default.toml", path)
    with (REPO / "config.default.toml").open("rb") as f:
        config = tomllib.load(f)
    with path.open("rb") as f:
        for section, values in tomllib.load(f).items():
            config.setdefault(section, {}).update(values)
    return config


class Core:
    def __init__(self, console: str):
        self.console = console
        self.signals = CoreSignals()
        s = self.signals
        self.chat_out = Out(s.reply_started, s.reply_text, s.reply_failed)
        self.trial_out = Out(s.trial_started, s.trial_text, s.trial_failed)
        self.loop = asyncio.new_event_loop()
        self.thread = threading.Thread(target=self._run, name="core", daemon=True)
        self.task = None
        self.persona = None
        self.draft = None      # 作りかけの人格（キャラ作りの間だけ）
        self.trial_index = None
        self.trial_after = 0   # この番号より後の trial の発言が、いまのお試しの会話
        self.shutdown_calls = 0
        self.done = threading.Event()  # 終了処理が終わった（Windows のセッション終了で画面のスレッドが待つ）
        self.loop_task = None  # メインループ（design.md §4.7）
        self.plan_task = None  # 行動予定「日付をまたいだら日記」の仕事
        self.plan_paused_until = 0.0
        self.backup_due = False  # 行動予定「日付をまたいだら写しを取る」の活性
        self.notice = None       # 起動の写しの失敗の知らせ。会話の窓に履歴を並べた後で出す
        self.swapping = False    # しまう・戻すの途中（入力とキャラ作りの操作を受けない）
        self.poke_rest_until = 0.0  # 突っつきの反応の後の休み（time.monotonic）
        self.after_tasks = set()  # 返事の後の裏の判定（返事1つに1つ）。主人の入力では取り消さない
        self.after_lock = asyncio.Lock()  # 裏の判定どうしの順番を守る（待った順に入る）
        self.fix = ""            # 点検の直しの指示。次の返事の文脈に1回だけ入れる
        self.epoch = 0           # キャラの通し番号。入れ替えのたびに進め、前のキャラの画面から届いた操作を見分ける
        self.changes = ""        # 本体の変化（T11）。版が上がった起動の間だけ、挨拶と返事の文脈に入れる

    # ── 画面のスレッドから呼ぶ口（値だけを渡す） ──

    def start(self):
        self.thread.start()

    def submit(self, text: str):
        self.loop.call_soon_threadsafe(self._on_input, text)

    def poke(self, x: int, y: int, side: str):
        self.loop.call_soon_threadsafe(self._on_poke, x, y, side)

    def shutdown(self, via: str):
        self.loop.call_soon_threadsafe(self._shutdown, via)

    def answer_seal(self, reseal: bool):
        self.loop.call_soon_threadsafe(self.seal_answer.set_result, reseal)

    # キャラ作りの画面から（design.md §3・§4.3）
    def create(self, method: str, text: str):
        self.loop.call_soon_threadsafe(self._begin, self._create, method, text)

    def pick(self, index: int):
        self.loop.call_soon_threadsafe(self._begin, self._pick, index)

    def trial_send(self, text: str):
        self.loop.call_soon_threadsafe(self._begin, self._trial, text)

    def back(self):
        self.loop.call_soon_threadsafe(self._back)

    def redo(self):
        self.loop.call_soon_threadsafe(self._begin, self._redo)

    def confirm(self):
        self.loop.call_soon_threadsafe(self._begin, self._confirm)

    # しまう・戻す（T10）
    def recreate(self):
        self.loop.call_soon_threadsafe(self._start_swap, "recreate", None, None)

    def restore(self, source: str, folder: str):
        self.loop.call_soon_threadsafe(self._start_swap, "restore", source, folder)

    def list_entries(self):
        self.loop.call_soon_threadsafe(self._list_entries)

    # 「自分について…」の小窓と、関係の変化の帯（T6）。epoch は、その画面に出ているキャラの通し番号
    def open_facts(self):
        self.loop.call_soon_threadsafe(self._open_facts)

    def set_fact(self, epoch: int, item: str, value: str):
        self.loop.call_soon_threadsafe(self._from_screen, epoch, self._set_fact, item, value)

    def remove_fact(self, epoch: int, item: str):
        self.loop.call_soon_threadsafe(self._from_screen, epoch, self._remove_fact, item)

    def decide(self, epoch: int, proposal: int, approve: bool):
        self.loop.call_soon_threadsafe(self._from_screen, epoch, self._decide, proposal, approve)

    # ── ここから下は核のスレッド ──

    def _run(self):
        asyncio.set_event_loop(self.loop)
        self.loop.set_exception_handler(
            lambda loop, ctx: log.error("core %s", ctx.get("message"), exc_info=ctx.get("exception")))
        self.loop.run_until_complete(self._main())

    async def _main(self):
        self.stopped = asyncio.Event()
        self.config = load_config()
        self._startup_backup()  # 核が DB を開く前に写す
        self.memory = Memory(DATA / "utsushimi.db")
        self.started = datetime.now()
        h, m = self.config["memory"]["day_start"].split(":")
        self.day_offset = timedelta(hours=int(h), minutes=int(m))
        self.inspect_every = self._inspect_every()
        log.info("data dir=%s", DATA_SOURCE)
        prev, prev_version = self.memory.begin_session(os.getpid(), VERSION)
        rows = self.memory.utterances()
        log.info("start console=%s prev_shutdown=%s loaded=%d", self.console, prev, len(rows))
        self._check_version(prev_version)
        if prev == "unclean":
            log.info("前回は正しく終わらなかった")
        target = self.config["llm"]["target"]
        self.llm = llm.make(self.config["llm"])
        # 核の乱数（禁則）：本番は OS の乱数で、種を持たない。種を読むのは呼び先が偽物のときだけ
        fake = target == "fake"
        self.rng = random.Random(self.config["creation"].get("seed", 0)) if fake else random.SystemRandom()
        log.info("llm target=%s rng source=%s", target, "fixed" if fake else "os")
        state = await self._load_persona()
        if state == "ok":
            self._open_chat("start")
        elif state == "absent":
            self.signals.creation_show.emit()
        await self.stopped.wait()

    def _inspect_every(self) -> int:
        value = self.config["inspection"]["interval"]
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            log.warning("inspection interval invalid value=%s", value)
            return INSPECT_EVERY
        return value

    async def _load_persona(self) -> str:
        """人格を読んで検査し、固めた値と比べる（design.md §4.1 の 3）。ok／absent／broken を返す。

        ファイルが無くても封の行があれば、固めた人格が消えた状態なので、キャラ作りにせず broken にする。
        """
        p = persona.Persona(PERSONA_DIR)
        if p.absent and self.memory.last_seal() is None:
            log.info("persona absent")
            return "absent"
        if p.problems:
            lines = []
            for name, heading, reason in p.problems:
                log.info("persona broken file=%s heading=%s reason=%s", name, heading, reason)
                if heading == "-":
                    lines.append(f"{name}：ファイルが無い")
                else:
                    lines.append(f"{name} の「{heading}」：" + ("見出しが無い" if reason == "missing" else "中身が空"))
            self.signals.persona_broken.emit(lines)
            return "broken"
        log.info("persona ok core=%s style=%s", p.hashes["core.md"], p.hashes["style.md"])
        seal = self.memory.last_seal()
        if seal != p.hashes:
            kind = "unsealed" if seal is None else "changed"
            log.info("persona %s", kind)
            self.seal_answer = self.loop.create_future()
            self.signals.persona_ask.emit(kind)
            if await self.seal_answer:
                self.memory.add_seal(p.hashes)
                log.info("persona resealed core=%s style=%s", p.hashes["core.md"], p.hashes["style.md"])
            else:
                log.info("persona kept")
        self.persona = p
        return "ok"

    # ── 写し（T9） ──

    def _startup_backup(self):
        """起動の写し。DB があり、人格のファイルが検査を通る起動だけで取る。"""
        p = persona.Persona(PERSONA_DIR)
        if not (DATA / "utsushimi.db").exists():
            reason = "no_db"
        elif p.absent:
            reason = "no_persona"
        elif p.problems:
            reason = "persona_broken"
        else:
            self._backup("startup")
            return
        log.info("backup skipped reason=%s", reason)

    def _backup(self, trigger: str):
        """核のスレッドで写しを取る。その間、核はほかの仕事をしない。取れなかったら会話の窓に知らせる。"""
        reason = backup.take(self.config, trigger)
        if reason is None:
            return
        text = f"相棒と記憶の写しを取れませんでした（{reason}）。会話はこのまま続けられます。写しの置き場：{backup.place(self.config)}"
        if trigger == "startup":
            self.notice = text  # 会話の窓に履歴を並べた後で出す
        else:
            self.signals.notice.emit(text)

    def _open_chat(self, via: str):
        """会話の窓を出し、キャラから最初のひと言をかける（起動したときと、キャラ作りで確定したとき）。"""
        self.signals.loaded.emit(self.persona.name, self.memory.utterances())
        if self.notice:
            self.signals.notice.emit(self.notice)
            self.notice = None
        self.signals.ready.emit(via)
        pending = self.memory.pending_proposal()
        if pending:  # 保留のまま終えた（しまった）提案を出し直す
            self.signals.proposal.emit(self.epoch, *pending)
            log.info("proposal shown id=%d", pending[0])
        log.info("warm n=%d", len(self.memory.diaries(self._today().isoformat(), WARM_DAYS)))
        self.task = self.loop.create_task(self._greet())
        if self.loop_task is None:
            self.loop_task = self.loop.create_task(self._main_loop())

    # ── 1日の区切り（design.md §4.6）。ある時刻は、その時刻から区切りの時刻を引いた日付の日に属する ──

    def _today(self):
        return (datetime.now() - self.day_offset).date()

    def _day_start(self, day) -> str:
        return (datetime.combine(day, datetime.min.time()) + self.day_offset).isoformat(timespec="milliseconds")

    # ── 文脈（design.md §4.2 の 2・3） ──

    def _persona_blocks(self, texts: dict[str, str]) -> list[dict]:
        """変わらない物を前に置き、見本までをキャッシュの区切りにする（ADR 0003）。"""
        return [
            {"type": "text", "text": INSTRUCTIONS},
            {"type": "text",
             "text": "# 人格の根っこ\n\n" + texts["core.md"] + "\n\n# 口調の見本（状況と発話の対）\n\n" + texts["style.md"],
             "cache_control": {"type": "ephemeral"}},
        ]

    def _system(self, texts: dict[str, str], memory: str = "", changes: str = "", life: str = "", fix: str = "") -> list[dict]:
        now = datetime.now()
        blocks = self._persona_blocks(texts)
        if life:
            blocks.append({"type": "text", "text": life})
        if memory:
            blocks.append({"type": "text", "text": memory})
        blocks.append({"type": "text", "text": f"今は {now:%Y-%m-%d}（{WEEKDAYS[now.weekday()]}）{now:%H:%M} です。"})
        if fix:
            blocks.append({"type": "text", "text": "# 口調と人柄の直し\n\n最近のあなたの返事は、人格の根っこからぶれていた。"
                                                  "次の返事は、ここに沿って直す。この指示のことには触れない。\n\n" + fix})
        if changes:  # 文脈の 5 の後（T11。N-2）
            blocks.append({"type": "text", "text": "# 本体の変化\n\n前回の起動の後、あなたが動いている本体が新しくなった。"
                                                  "変わったことは次のとおり。\n\n" + changes})
        return blocks

    # ── 本体の版（T11。N-2） ──

    def _check_version(self, prev: str | None):
        """前回の起動の版と今の版を比べ、上がっていれば、その間の「変わったこと」をこの起動の間の文脈に入れる。

        prev は begin_session が返した前回の版（前の行が無ければ None、版の無い行なら空の文字列）。
        """
        if prev is None:  # そのキャラの最初の起動
            source, prev, changed = "none", "none", "first"
        else:
            source = "column" if prev else "assumed"
            prev = prev or ASSUMED
            old, new = _vkey(prev), _vkey(VERSION)
            changed = "up" if new > old else "same" if new == old else "down"
        notes = _notes(prev, VERSION) if changed == "up" else []
        self.changes = "\n\n".join(notes)
        log.info("version now=%s prev=%s prev_source=%s changed=%s notes=%d", VERSION, prev, source, changed, len(notes))

    @staticmethod
    def _life_text(facts: list, trends: list) -> str:
        """文脈の 3：主人について（L6）と、承認された関係の変化（L2・L5）。どちらも全件で、上限を超えても削らない。"""
        parts = []
        if facts:
            parts.append("# 主人について（主人が話したことと、主人が書いたこと）\n\n"
                         + "\n".join(f"- {item}：{value}" for item, value, _ in facts))
        if trends:
            parts.append("# あなたに起きた変化（主人と過ごすうちに変わり、主人が認めたこと）\n\n" + "\n".join(f"- {t}" for t in trends))
        return "\n\n".join(parts)

    def _memory_text(self, diaries: list, recalled: list) -> str:
        """文脈の 4：直近の日記（Warm）と、検索で引いた昔の発言（Cold）。"""
        parts = []
        if diaries:
            parts.append("# 直近の日記（あなたが書いたもの）\n\n" + "\n\n".join(f"## {d}\n{body}" for d, body in diaries))
        if recalled:
            name = self.persona.name
            parts.append("# 思い出した昔の会話\n\n" + "\n".join(
                f"- {at[:10]} {'主人' if speaker == 'master' else name}：{body}" for _, at, speaker, body in recalled))
        return "\n\n".join(parts)

    def _context(self, kind: str, text: str | None = None, cue: str | None = None):
        """文脈を組み、上限を超えたら昔の発言 → 日記 → 今日の会話の古い方の順に削る（BH-17）。(system, history) を返す。

        固定の指示・人格の根っこ・口調の見本・主人について・承認された関係の変化と、主人の最後の発言（返事のとき）は削らない。
        点検の直しの指示は、返事の文脈に入れた時に使い切る。
        """
        facts, trends = self.memory.facts(), self.memory.trends()
        life = self._life_text(facts, trends)
        fix = ""
        if kind == "reply":
            fix, self.fix = self.fix, ""
        today = self._today()
        start = self._day_start(today)
        diaries = self.memory.diaries(today.isoformat(), WARM_DAYS)
        query = _recall_query(text) if text else ""
        recalled = self.memory.recall(query, start, RECALL) if query else []
        if kind == "reply":
            log.info("recall ids=%s", ",".join(str(r[0]) for r in recalled) or "-")
        talk = self.memory.talk(start)
        keep = 1 if kind == "reply" else 0
        limit = self.config["context"]["limit"]
        fixed = sum(len(b["text"]) for b in self._system(self.persona.texts, changes=self.changes, life=life, fix=fix))

        def chars(row):  # 突っつきの反応は、前に置く合図と組で数える
            return len(row[2]) + (len(POKED) if row[0] == "poke" else 0)

        def size():
            return fixed + len(self._memory_text(diaries, recalled)) + sum(map(chars, talk)) + len(cue or "")

        cuts = {"recall": [0, 0], "diary": [0, 0], "today": [0, 0]}
        while size() > limit:
            if recalled:
                part, n = "recall", len(recalled.pop(0)[3])
            elif diaries:
                part, n = "diary", len(diaries.pop(0)[1])
            elif len(talk) > keep:
                part, n = "today", chars(talk.pop(0))
            else:
                break
            cuts[part][0] += 1
            cuts[part][1] += n
        for part, (n, cut) in cuts.items():
            if n:
                log.info("context cut part=%s n=%d chars=%d", part, n, cut)
        total = size()
        if total > limit:
            log.info("context over limit=%d total=%d", limit, total)
        pokes = sum(r[0] == "poke" for r in talk)
        log.info("context kind=%s limit=%d total=%d fixed=%d recall=%d diary=%d today=%d changes=%d pokes=%d"
                 " facts=%d trends=%d fix=%d", kind, limit, total, fixed, len(recalled), len(diaries), len(talk) - pokes,
                 len(self.changes), pokes, len(facts), len(trends), bool(fix))
        history = []
        for row in talk:
            if row[0] == "poke":
                history.append(("master", POKED))
            history.append(row[1:])
        return self._system(self.persona.texts, self._memory_text(diaries, recalled), self.changes, life, fix), history

    async def _call(self, kind: str, system: list[dict], history: list, out: Out, cue: str | None = None,
                    effort: str | None = None, since: float | None = None):
        """LLM を呼び、最初の文字までの時間（since から。無ければ呼び出しから）と使用量をログに残す。
        失敗は out で画面に知らせて None を返す。"""
        out.started.emit()
        since = since or time.monotonic()
        waiting = kind != "trial"  # お試しの会話では測らない

        def on_text(text):
            nonlocal waiting
            if waiting:
                waiting = False
                log.info("first text kind=%s ms=%d", kind, (time.monotonic() - since) * 1000)
            out.text.emit(text)

        try:
            body, stop, usage = await self.llm.reply(system, history, on_text, cue, effort)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.exception("%s failed", kind)
            out.failed.emit(type(e).__name__)
            return None
        if usage:  # 偽物の呼び先は使用量を持たない
            llm.log_usage(kind, usage)
        if body is None:
            log.info("%s refused stop_reason=%s", kind, stop)
            out.failed.emit("refusal")
            return None
        return body, stop

    async def _greet(self):
        """起動したら、キャラから最初のひと言（Bug-7：今の日時を文脈に入れる）。"""
        try:
            system, history = self._context("greet", cue=GREETING_CUE)
            result = await self._call("greet", system, history, self.chat_out, GREETING_CUE)
        except asyncio.CancelledError:
            log.info("greet cancelled")
            raise
        if result:
            gid = self.memory.add_utterance("companion", result[0])
            log.info("greet id=%d stop_reason=%s", gid, result[1])
            self.signals.reply_done.emit()

    def _on_poke(self, x: int, y: int, side: str):
        """突っつかれた（design.md §4.9）。反応するか捨てるかを決める。主人の入力としては数えない（行動予定は止めない）。"""
        if self.shutdown_calls or self.swapping or not self.persona:
            result = "ignored"
        elif self.task and not self.task.done():
            result = "busy"  # 反応・挨拶・返事のどれかを作っている
        elif time.monotonic() < self.poke_rest_until:
            result = "cooldown"
        else:
            result = "react"
        log.info("poke x=%d y=%d side=%s result=%s", x, y, side, result)
        if result == "react":
            self.task = self.loop.create_task(self._react())

    async def _react(self):
        """突っつきへの短い反応。終わりまで作れた物だけを種類 poke で残す。主人が送ったら _on_input が取り消す。"""
        try:
            system, history = self._context("poke", cue=POKE_CUE)
            result = await self._call("poke", system, history, self.chat_out, POKE_CUE, POKE_EFFORT)
        except asyncio.CancelledError:
            log.info("poke cancelled")
            raise
        finally:
            self.poke_rest_until = time.monotonic() + POKE_REST
        if result:
            pid = self.memory.add_utterance("companion", result[0], "poke")
            log.info("poke reply id=%d stop_reason=%s", pid, result[1])

    def _on_input(self, text: str):
        if self.shutdown_calls or self.swapping:
            return
        self.plan_paused_until = time.monotonic() + IDLE  # 入力が止むまで、行動予定は活性にならない
        if self.task and not self.task.done():
            self.task.cancel()  # 主人の入力が最優先。挨拶や突っつきの反応の途中なら引く
        self.task = self.loop.create_task(self._converse(text))

    async def _converse(self, text: str):
        # 主人の発言は LLM より先にコミットする（ADR 0002・0004）。行動予定を引くのはその後（design.md §4.2 の 1）
        uid = self.memory.add_utterance("master", text)
        since = time.monotonic()
        await self._cancel_plan("input")
        log.info("send id=%d", uid)
        self.signals.said.emit("master", text)
        system, history = self._context("reply", text)
        result = await self._call("reply", system, history, self.chat_out, since=since)
        if result is None:
            return
        body, stop = result
        rid = self.memory.add_utterance("companion", body)
        log.info("reply id=%d stop_reason=%s", rid, stop)
        self.signals.reply_done.emit()
        task = self.loop.create_task(self._after(uid, rid))
        self.after_tasks.add(task)
        task.add_done_callback(self.after_tasks.discard)

    # ── 返事の後の裏の判定（design.md §4.2 の 6。T6） ──

    async def _after(self, uid: int, rid: int):
        """返事 rid の元になった主人の発言 uid について、要る判定だけを順に行う。次の返事は、これを待たない。

        終了と入れ替えでは取り消す（失うのは判定だけで、発言は残っている）。前の返事の分が終わってから始める。
        """
        try:
            async with self.after_lock:
                await self._judge("fact", rid, self._judge_fact, uid)
                count = self.memory.master_count(uid)
                if count % TREND_EVERY == 0:
                    today = self._today().isoformat()
                    reason = ("pending" if self.memory.pending_proposal() else
                              "today" if self.memory.proposed_on(today) else None)
                    if reason:
                        log.info("proposal skipped reason=%s", reason)
                    else:
                        await self._judge("trend", rid, self._judge_trend, rid, today)
                if count % self.inspect_every == 0:
                    await self._judge("inspect", rid, self._inspect, uid, rid, count)
        except asyncio.CancelledError:
            log.info("after cancelled reply=%d", rid)
            raise

    async def _judge(self, kind: str, rid: int, job, *args):
        """裏の判定を1つ行う。失敗したらログに残すだけで、やり直さず、画面にも出さない。"""
        log.info("after begin kind=%s reply=%d", kind, rid)
        t0 = time.monotonic()
        try:
            await job(*args)
        except Exception as e:
            log.error("after failed kind=%s reason=%s", kind, type(e).__name__, exc_info=e)
            return
        log.info("after done kind=%s reply=%d ms=%d", kind, rid, (time.monotonic() - t0) * 1000)

    async def _judge_fact(self, uid: int):
        """主人の発言1つから、はっきり言われた主人のことを記録に書く（BH-18）。"""
        prompt = FACT_PROMPT.format(
            facts="\n".join(f"- {item}：{value}" for item, value, _ in self.memory.facts()) or "（まだ無い）",
            before=self.memory.said_before(uid) or "（無い）", body=self.memory.utterance(uid)[1],
            item=FACT_ITEM, value=FACT_VALUE)
        found = (await self.llm.json("fact", FACT_SYSTEM, prompt, FACT_SCHEMA, AFTER_EFFORT))["facts"]
        found = [(f["item"].strip(), f["value"].strip()) for f in found]
        found = [(i, v) for i, v in found if 0 < len(i) <= FACT_ITEM and 0 < len(v) <= FACT_VALUE]
        log.info("fact judged id=%d n=%d", uid, len(found))
        for item, value in found:
            self._write_fact(item, value, "conversation", uid)
        if found:
            self._send_facts(False)

    def _write_fact(self, item: str, value: str, source: str, uid: int | None = None):
        fact, moved, kept = self.memory.set_fact(item, value, source, uid)
        if kept:
            log.info("fact kept fact=%d reason=%s", fact, kept)
        else:
            log.info("fact set fact=%d history=%s source=%s", fact, moved or "-", source)

    async def _judge_trend(self, rid: int, today: str):
        """日記と今日の会話から、相棒の側に起きた変化の候補を1つまで求め、保留の提案として帯に出す（BH-22）。"""
        def listed(bodies):
            return "\n".join(f"- {b}" for b in bodies) or "（無い）"

        diaries = self.memory.diaries(today, WARM_DAYS)
        talk = [(speaker, body) for i, speaker, body in self.memory.since(self._day_start(self._today())) if i <= rid]
        prompt = TREND_PROMPT.format(
            diaries="\n\n".join(f"## {d}\n{body}" for d, body in diaries) or "（無い）", talk=self._lines(talk),
            approved=listed(self.memory.trends()), dismissed=listed(self.memory.dismissed()))
        answer = await self.llm.json("trend", self._persona_blocks(self.persona.texts), prompt, TREND_SCHEMA, AFTER_EFFORT)
        body = answer["proposal"].strip()
        if not body or len(body.splitlines()) > 1 or len(body) > TREND_MAX:
            log.info("proposal none")
            return
        pid = self.memory.add_proposal(today, body)
        log.info("proposal created id=%d", pid)
        self.signals.proposal.emit(self.epoch, pid, body)

    async def _inspect(self, uid: int, rid: int, count: int):
        """人格のぶれの点検（BH-23）。ぶれていれば、次の返事の文脈に直しの指示を1回だけ入れる。"""
        texts = self.persona.texts
        prompt = INSPECT_PROMPT.format(
            core=texts["core.md"], style=texts["style.md"],
            trends="\n".join(f"- {t}" for t in self.memory.trends()) or "（無い）",
            talk=self._lines(self.memory.exchange(uid, rid, self.inspect_every)))
        answer = await self.llm.json("inspect", INSPECT_SYSTEM, prompt, INSPECT_SCHEMA, AFTER_EFFORT)
        if answer["drift"]:
            self.fix = answer["fix"]
        log.info("inspect done count=%d drift=%s", count, "yes" if answer["drift"] else "no")

    def _lines(self, rows: list[tuple[str, str]]) -> str:
        """(speaker, body) の並びを、名前つきの行にする。"""
        return "\n".join(f"{'主人' if speaker == 'master' else self.persona.name}：{body}" for speaker, body in rows)

    # ── 「自分について…」の小窓と、関係の変化の帯からの操作（T6） ──

    def _from_screen(self, epoch: int, job, *args):
        """入れ替えの途中・終了処理中と、前のキャラの画面から届いた操作は捨てる。"""
        if not self.shutdown_calls and not self.swapping and epoch == self.epoch:
            job(*args)

    def _open_facts(self):
        if not self.shutdown_calls and not self.swapping and self.persona:
            self._send_facts(True)

    def _send_facts(self, show: bool):
        self.signals.facts.emit(self.epoch, self.memory.facts(), show)

    def _set_fact(self, item: str, value: str):
        self._write_fact(item, value, "master")
        self._send_facts(False)

    def _remove_fact(self, item: str):
        moved = self.memory.remove_fact(item)
        if moved:
            log.info("fact removed history=%d", moved)
        self._send_facts(False)

    def _decide(self, proposal: int, approve: bool):
        """主人が帯のボタンを押した。2度押しの2回目は、もう保留でないので何もしない。"""
        if approve:
            trend = self.memory.approve(proposal)
            if trend is None:
                return
            log.info("proposal approved id=%d trend=%d", proposal, trend)
        else:
            if not self.memory.dismiss(proposal):
                return
            log.info("proposal dismissed id=%d", proposal)
        self.signals.proposal_decided.emit()

    # ── キャラ作り（design.md §4.3。BH-06〜BH-11・BH-41・BH-42） ──

    def _begin(self, job, *args):
        """キャラ作りの画面の操作から、核の仕事を1つ始める。終わりかけなら始めない。"""
        if not self.shutdown_calls and not self.swapping:
            self.task = self.loop.create_task(job(*args))

    async def _create(self, method: str, text: str):
        self.draft = creation.Draft(method, text)
        log.info("creation begin method=%s", method)
        await self._generate()

    async def _redo(self):
        """作り直す：同じ入力のまま、段2（連想）からやり直す。"""
        log.info("creation redo")
        await self._generate()

    async def _generate(self):
        """段1〜4：連想を広げて核の乱数で選び、調べ、候補を作る。失敗したら入力の画面へ戻す。"""
        d, count = self.draft, self.config["creation"]["associations"]
        d.reset()
        stage = "associate"
        try:
            self.signals.creation_stage.emit("連想を広げています…")
            offered = await creation.associate(self.llm, self.rng, d, count)
            log.info("creation associations setting=%d offered=%d chosen=%d", count, offered, len(d.associations))
            stage = "search"
            creation.choose_words(self.rng, d)
            self.signals.creation_stage.emit("調べています：" + "、".join(d.words))
            await creation.research(self.llm, d)
            log.info("creation search words=%d queries=%d", len(d.words), d.searches)
            stage = "integrate"
            self.signals.creation_stage.emit("候補をまとめています…" if d.method == "omakase" else "人格の根っこを書いています…")
            await creation.integrate(self.llm, d)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self._creation_failed(stage, e)
            return
        log.info("creation candidates n=%d", len(d.candidates))
        self._show_candidates()

    def _show_candidates(self):
        self.signals.creation_candidates.emit([(c["C1"], c["C4"]) for c in self.draft.candidates])

    def _creation_failed(self, stage: str, e: Exception):
        log.error("creation failed stage=%s reason=%s", stage, type(e).__name__, exc_info=e)
        self.signals.creation_failed.emit(type(e).__name__)

    async def _pick(self, index: int):
        """候補を選ぶ。その候補の口調の見本（段5）を作ってから、お試しの会話に入る（BH-08）。"""
        d = self.draft
        log.info("creation pick index=%d", index)
        if index not in d.styles:
            self.signals.creation_stage.emit("口調の見本を作っています…")
            try:
                await creation.style(self.llm, d, index)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                self._creation_failed("style", e)
                return
            log.info("creation style index=%d", index)
        self.trial_index, self.trial_after = index, self.memory.last_id()
        self.signals.creation_trial.emit(d.candidates[index]["C1"])

    async def _trial(self, text: str):
        """お試しの会話。本物の対話と同じ文脈の組み方で、発言は種類 trial で残す（確定した後の文脈には入れない）。"""
        uid = self.memory.add_utterance("master", text, "trial")
        log.info("trial send id=%d", uid)
        self.signals.trial_said.emit(text)
        d, i = self.draft, self.trial_index
        texts = {"core.md": creation.core_md(d, i), "style.md": creation.style_md(d, i)}
        history = self.memory.utterances(HISTORY, "trial", self.trial_after)
        result = await self._call("trial", self._system(texts), history, self.trial_out)
        if result is None:
            return
        rid = self.memory.add_utterance("companion", result[0], "trial")
        log.info("trial reply id=%d stop_reason=%s", rid, result[1])
        self.signals.trial_done.emit()

    def _back(self):
        """やり直す：同じ候補の並びに戻る。"""
        log.info("creation back")
        self._show_candidates()

    async def _confirm(self):
        """確定（BH-08・BH-19）：選んだ候補の人格を書いて固め、起動し直さずに会話の窓へ移る。"""
        d, i = self.draft, self.trial_index
        files = {"core.md": creation.core_md(d, i), "style.md": creation.style_md(d, i),
                 "origin.md": creation.origin_md(d, self.llm.model)}
        try:
            sealed = persona.seal(PERSONA_DIR, files, self.memory)
        except Exception as e:
            self._creation_failed("seal", e)
            return
        log.info("persona sealed core=%s style=%s", sealed["core.md"], sealed["style.md"])
        self.draft = None
        if await self._load_persona() == "ok":
            self._open_chat("creation")

    # ── しまう・戻す（T10。BH-40） ──

    def _start_swap(self, kind: str, source: str | None, folder: str | None):
        if not self.shutdown_calls and not self.swapping:
            self.swapping = True
            self.signals.facts_close.emit()
            self.loop.create_task(self._swap(kind, source, folder))

    def _list_entries(self):
        self.signals.entries.emit(shelf.entries(self.config))

    async def _swap(self, kind: str, source: str | None, folder: str | None):
        """今のキャラをしまい、作り直しならキャラ作りへ、戻すなら選んだ物を置き場に置いて起動と同じ順で会話を始める。

        しまう前に写しを1つ取る。どこかで失敗したら、置き場を元に戻して入れ替えをやめ、今のキャラのまま知らせる。
        """
        log.info("swap begin kind=%s source=%s name=%s", kind, source or "-", folder or "-")
        try:
            # 返事・挨拶・行動予定・裏の判定の仕事を取り消す。メインループも止める（DB を閉じるので）
            tasks = [t for t in (self.task, self.plan_task, self.loop_task, *self.after_tasks) if t]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self.task = self.plan_task = self.loop_task = None
            current = self.persona
            reason = backup.take(self.config, "swap", folder if source == "backup" else None)
            if reason:
                return self._swap_failed("backup", reason, current)
            t0 = time.monotonic()
            counts = self.memory.counts()
            self.memory.end_session("swap")
            self.memory.close_for_move()
            shelved = None
            if current is None and counts["utterances"] == 0:
                shelf.discard_empty()
                log.info("shelve skipped reason=empty")
            else:
                why = "recreate" if kind == "recreate" else "swap"
                try:
                    shelved = shelf.put_away(why, current.name if current else "（作りかけ）", counts)
                except OSError as e:
                    return self._swap_failed("shelve", type(e).__name__, current)
                log.info("shelve done name=%s reason=%s ms=%d utterances=%d diaries=%d", shelved, why,
                         (time.monotonic() - t0) * 1000, counts["utterances"], counts["diaries"])
            self.persona = None
            self.draft = None
            if kind == "recreate":
                self._check_version(self._reopen())
                self._part()
                self.signals.hide_all.emit()
                self.signals.creation_show.emit()
                return
            t0 = time.monotonic()
            try:
                if source == "shelf":
                    shelf.take_out(folder)
                else:
                    shelf.copy_from_backup(folder, self.config)
            except OSError as e:
                if shelved:  # しまったキャラを置き場へ戻す
                    shelf.take_out(shelved)
                return self._swap_failed("restore", type(e).__name__, current)
            prev_version = self._reopen()
            self._part()
            counts = self.memory.counts()
            log.info("restore done source=%s name=%s ms=%d utterances=%d diaries=%d", source, folder,
                     (time.monotonic() - t0) * 1000, counts["utterances"], counts["diaries"])
            self._check_version(prev_version)
            state = await self._load_persona()
            if state == "ok":
                self._open_chat("restore")
            elif state == "absent":  # 戻したのが作りかけ
                self.signals.hide_all.emit()
                self.signals.creation_show.emit()
        finally:
            self.swapping = False

    def _part(self):
        """前のキャラと別れた：直しの指示を捨て、前のキャラの画面から届く操作を受けないようにする。"""
        self.epoch += 1
        self.fix = ""

    def _reopen(self) -> str | None:
        """置き場の DB を開き直し、起動と同じく lifecycle の始まりを記録する。前回の版（begin_session の値）を返す。

        入れ替えをやめて今のキャラの DB を開き直すときは、版を比べ直さない（本体の変化はこの起動の間、そのまま入れる）。
        """
        self.memory = Memory(DATA / "utsushimi.db")
        _, prev_version = self.memory.begin_session(os.getpid(), VERSION)
        self.started = datetime.now()
        return prev_version

    def _swap_failed(self, step: str, reason: str, current):
        """入れ替えをやめた。DB が閉じていれば開き直し、今のキャラのまま続ける。"""
        log.warning("swap failed step=%s reason=%s", step, reason)
        if step != "backup":
            self._reopen()
        self.persona = current
        if current:
            self.loop_task = self.loop.create_task(self._main_loop())
        self.signals.reply_done.emit()  # 取り消した返事の待ちを解く
        self.signals.notice.emit(f"キャラを入れ替えられませんでした（{step}：{reason}）。今のキャラのまま続けます。")

    # ── メインループと行動予定（design.md §4.7。保護指定2） ──

    async def _main_loop(self):
        """1秒ごとに行動予定の活性を計算し、活性なら仕事を始める。止まらない。活性の計算に LLM を呼ばない（BH-26）。"""
        day = self._today()
        paused = False
        while True:
            await asyncio.sleep(1)
            today = self._today()
            if today != day:
                day = today
                log.info("day change to=%s", day)
                self.backup_due = True
            if time.monotonic() < self.plan_paused_until:
                paused = True
                continue
            if paused:
                paused = False
                log.info("plan resume")
            # 行動予定「日付をまたいだら写しを取る」。日記より先に取る。短く LLM を呼ばないので、走り始めたら取り消さない
            if self.backup_due:
                self.backup_due = False
                log.info("plan active name=backup")
                self._backup("daychange")
            if self.plan_task and not self.plan_task.done():
                continue
            # 行動予定「日付をまたいだら日記」：今日より前で、発言があって日記の無い日
            date = self.memory.missing_diary(_shift(self.day_offset), self._day_start(today))
            if date:
                log.info("plan active name=diary date=%s", date)
                end = datetime.fromisoformat(self._day_start(datetime.fromisoformat(date).date() + timedelta(days=1)))
                trigger = "startup" if end <= self.started else "daychange"
                self.plan_task = self.loop.create_task(self._write_diary(date, trigger))

    async def _cancel_plan(self, reason: str):
        """すべての行動予定を非活性に戻し、走っている仕事を止める（design.md §4.2 の 1）。"""
        if self.plan_task and not self.plan_task.done():
            log.info("plan inactive name=diary reason=%s", reason)
            t0 = time.monotonic()
            self.plan_task.cancel()
            await asyncio.gather(self.plan_task, return_exceptions=True)
            log.info("plan cancel name=diary ms=%d", (time.monotonic() - t0) * 1000)

    async def _write_diary(self, date: str, trigger: str):
        """1日分の dialogue の発言から、キャラの視点で日記を書いて足す（BH-15）。"""
        day = datetime.fromisoformat(date).date()
        rows = self.memory.since(self._day_start(day), self._day_start(day + timedelta(days=1)))
        name = self.persona.name
        lines = "\n".join(f"{'主人' if speaker == 'master' else name}：{body}" for _, speaker, body in rows)
        try:
            body = await self.llm.text("diary", self._persona_blocks(self.persona.texts),
                                       DIARY_PROMPT.format(date=date, lines=lines))
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.error("diary failed date=%s reason=%s", date, type(e).__name__, exc_info=e)
            self.plan_paused_until = time.monotonic() + IDLE  # 続けて呼び直さない
            return
        if self.memory.add_diary(date, body):
            log.info("diary created date=%s trigger=%s", date, trigger)
        else:
            log.info("diary exists date=%s", date)

    async def _shutdown_diary(self):
        """終了のとき、窓とトレイを消した後で今日の日記を書く。上限を超えたら書かずに終える（design.md §4.6）。"""
        if not self.persona:
            return
        today = self._today()
        date = today.isoformat()
        if not self.memory.since(self._day_start(today)):
            return
        if self.memory.has_diary(date):
            log.info("diary exists date=%s", date)
            return
        try:
            await asyncio.wait_for(self._write_diary(date, "shutdown"), DIARY_TIMEOUT)
        except TimeoutError:
            log.info("diary timeout date=%s", date)

    def _shutdown(self, via: str):
        """終了処理は核の中の1か所だけ。1回目だけが進む（design.md §4.8）。"""
        self.shutdown_calls += 1
        log.info("shutdown begin via=%s call=%d", via, self.shutdown_calls)
        if self.shutdown_calls > 1:
            log.info("shutdown already in progress")
            return
        self.signals.hide_all.emit()
        if self.task:
            self.task.cancel()
        self.loop.create_task(self._finish(via))

    async def _finish(self, via: str):
        for task in (self.loop_task, self.plan_task):
            if task:
                task.cancel()
        after = list(self.after_tasks)
        for task in after:
            task.cancel()
        await asyncio.gather(*(t for t in (self.task, self.loop_task, self.plan_task, *after) if t), return_exceptions=True)
        if via == "session_end":
            log.info("diary skipped reason=session_end")  # Windows が待つのは数秒なので書かない（design.md §4.8）
        else:
            await self._shutdown_diary()
        await self.llm.close()
        if self.persona:
            h = persona.hashes(PERSONA_DIR)
            log.info("persona at_exit core=%s style=%s", h.get("core.md"), h.get("style.md"))
        self.memory.end_session(via)
        self.memory.close()
        log.info("shutdown done")
        self.done.set()
        self.signals.finished.emit()
        self.stopped.set()


def _vkey(version: str) -> tuple[int, ...]:
    """版を「.」で区切った数の並びとして比べる。"""
    return tuple(int(n) for n in version.split("."))


def _notes(prev: str, now: str) -> list[str]:
    """CHANGES.md の、prev より新しく now までの見出しの文を、古い順に返す。now の見出しが無ければログに残す。"""
    sections, key = {}, None
    for line in (REPO / "CHANGES.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            key = line[3:].strip()
            sections[key] = []
        elif key:
            sections[key].append(line)
    if now not in sections:
        log.warning("version notes missing version=%s", now)
    picked = sorted((v for v in sections if _vkey(prev) < _vkey(v) <= _vkey(now)), key=_vkey)
    return ["\n".join(sections[v]).strip() for v in picked]


def _shift(offset: timedelta) -> str:
    """発言の時刻から1日の区切りを引く SQLite の修飾子。"""
    return f"-{int(offset.total_seconds() // 60)} minutes"


def _recall_query(text: str) -> str:
    """検索語：主人の入力の、空白と記号を含まない3文字の切れ目をすべて OR でつなぐ（trigram）。3文字に満たなければ空。"""
    grams = dict.fromkeys(run[i:i + 3] for run in re.findall(r"\w{3,}", text) for i in range(len(run) - 2))
    return " OR ".join(f'"{g}"' for g in grams)
