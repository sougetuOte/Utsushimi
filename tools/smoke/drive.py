"""実起動の確かめを回す道具（docs/smoke-test.md）。自動テストではない。

項目ごとの手順は、これを読み込むスクリプトに書いて `data/smoke/<タスク>/` に置く。リポジトリの `.venv` の Python で走らせる：

    sys.path.insert(0, "<リポジトリ>/tools/smoke")
    import drive
    drive.use("t7")
    drive.make_place("A", target="fake")
    run = drive.launch("A")          # コンソールから起動する
    drive.seal(run)                  # 手で置いた人格を「この内容で固め直す」
    drive.send(run, "こんにちは")
    drive.quit(run)                  # Ctrl+C で終える

置き場はいつも `data/smoke/<タスク>/<名前>/` で、主人の `data/` では起動できない。
窓への合図は、送る前に窓のプロセス番号を確かめ、確かめの本アプリの窓にだけ送る。マウスとキーボードを動かすのは tray だけ。
"""
import ctypes
import hashlib
import os
import re
import sqlite3
import subprocess
import sys
import time
from collections import namedtuple
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
EDGE = 8  # 窓の縁の幅（ui.EDGE と同じ。Qt の論理座標）
SMOKE = None  # use() で決める

Run = namedtuple("Run", "name pid start")  # 置き場の名前・実体のプロセス番号・起動の前のログの行数

CORE = """## C1 名前
ナギ

## C2 一人称
わたし

## C3 二人称
あなた

## C4 人格核文
確かめのために手で書いた、穏やかで聞き上手な相棒。

## C5 性格軸
- 好奇心：話の続きを知りたがる
- 思いやり：相手の調子を先に気にかける

## C6 口調パターン
です・ます調で、やわらかく話す。

## C7 口癖
- そうなんですね

## C8 年齢感
落ち着いた二十代

## C9 価値観
相手の話を最後まで聞くこと。

## C10 禁忌
- 話をさえぎらない

## C11 知識の自己認識
知らないことは知らないと言う。
"""
STYLE = """## S1 日常会話
（朝のあいさつ）おはようございます。今日はどんな一日にしますか。

## S2 感情表現（喜）
（いい知らせを聞いて）わあ、それはうれしいですね。

## S3 感情表現（怒／不快）
（約束を破られて）それは、ちょっと困りました。

## S4 感情表現（悲／寂）
（しばらく会えないと聞いて）少しさみしくなりますね。

## S5 困惑／不知
（知らないことを聞かれて）えっと、それはわたしにも分からないです。

## S6 ユーモア
（雨続きで）傘のほうが働き者になってしまいましたね。

## S7 沈黙破り
（しばらく黙っていたあとで）そういえば、お茶は冷めていませんか。
"""

# ── 置き場 ──


def use(task: str):
    """確かめの置き場の親を `data/smoke/<タスク>/` にする。"""
    global SMOKE
    SMOKE = REPO / "data" / "smoke" / task
    SMOKE.mkdir(parents=True, exist_ok=True)


def place(name: str) -> Path:
    return SMOKE / name


def make_place(name: str, persona: bool = True, **settings):
    """置き場を作り、設定と、手で書いた人格を置く。settings は set_config と同じ。"""
    p = place(name)
    p.mkdir()
    (p / "config.toml").write_bytes((REPO / "config.default.toml").read_bytes())
    set_config(name, **settings)
    if persona:
        (p / "persona").mkdir()
        (p / "persona" / "core.md").write_text(CORE, encoding="utf-8", newline="\n")
        (p / "persona" / "style.md").write_text(STYLE, encoding="utf-8", newline="\n")


def set_config(name: str, **settings):
    """置き場の config.toml の値を替える（例：target="fake", day_start="14:05", limit=6000）。"""
    path = place(name) / "config.toml"
    text = path.read_text(encoding="utf-8")
    for key, value in settings.items():
        line = f"{key} = {value}" if isinstance(value, int) else f'{key} = "{value}"'
        text, n = re.subn(rf"(?m)^{key} = .*$", line, text)
        assert n == 1, key
    path.write_text(text, encoding="utf-8")


def db(name: str, sql: str, args=()) -> list:
    """置き場の DB を読み取り専用で引く。"""
    c = sqlite3.connect((place(name) / "utsushimi.db").as_uri() + "?mode=ro", uri=True)
    try:
        return c.execute(sql, args).fetchall()
    finally:
        c.close()


def sha(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ── ログ ──


def log_lines(name: str) -> list[str]:
    p = place(name) / "logs" / "utsushimi.log"
    return p.read_text(encoding="utf-8").splitlines() if p.exists() else []


def lines_of(run: Run, pattern: str = "") -> list[str]:
    return [l for l in log_lines(run.name)[run.start:] if f"pid={run.pid} " in l and re.search(pattern, l)]


def wait_log(run: Run, pattern: str, count: int = 1, timeout: float = 60) -> str:
    """この起動のログに、pattern の行が count 本そろうまで待ち、count 本目を返す。"""
    end = time.time() + timeout
    while time.time() < end:
        found = lines_of(run, pattern)
        if len(found) >= count:
            return found[count - 1]
        time.sleep(0.1)
    raise TimeoutError(f"{run}: {pattern} x{count}")


# ── 起動と終了 ──


def launch(name: str, real: bool = False, body: Path = REPO, args=(), lnk: Path | None = None) -> Run:
    """本アプリを起動して、核が動き出すまで待つ。ふつうは新しいコンソールから、lnk を渡せばそのショートカットから。

    real でなければダミーのキーを渡す（誤って本物の API を呼ばない）。body は起動する本体のリポジトリ（前の版を動かすとき）。
    """
    start = len(log_lines(name))
    env = dict(os.environ, UTSUSHIMI_DATA=str(place(name)))
    env.pop("UTSUSHIMI_DETACHED", None)
    if not real:
        env["ANTHROPIC_API_KEY"] = "dummy"
    if lnk:  # ショートカットから開く起動は、開いた側の環境を継ぐ
        old = dict(os.environ)
        os.environ.clear()
        os.environ.update(env)
        try:
            os.startfile(lnk)
        finally:
            os.environ.clear()
            os.environ.update(old)
    else:
        subprocess.Popen([body / ".venv" / "Scripts" / "python.exe", "-m", "utsushimi", *args], cwd=body, env=env,
                         creationflags=subprocess.CREATE_NEW_CONSOLE)
    end = time.time() + 60
    while time.time() < end:
        for line in log_lines(name)[start:]:
            if re.search(r"start console=|instance exists", line):
                return Run(name, int(re.search(r"pid=(\d+)", line)[1]), start)
        time.sleep(0.1)
    raise TimeoutError(f"launch {name}")


def quit(run: Run):
    """コンソールへ Ctrl+C を送り、終了処理（日記を含む）が終わるまで待つ。"""
    subprocess.run([sys.executable, HERE / "ctrlc.py", str(run.pid)], check=True)
    wait_log(run, "shutdown done", timeout=120)


def kill(run: Run):
    subprocess.run(["taskkill", "/F", "/PID", str(run.pid)], check=True, capture_output=True)


# ── 窓の中の部品（UI オートメーション） ──


def _pwsh(script: str, *args) -> str:
    r = subprocess.run(["pwsh", "-NoProfile", "-File", HERE / script, *map(str, args)],
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(f"{script} {args}: {r.stdout}{r.stderr}")
    return r.stdout.strip()


def uia(run: Run, action: str, name: str = "", cls: str = "", value: str = "") -> str:
    """action は exists・invoke・set・select・text・closewin（uia.ps1）。cls だけを渡すと、名前の付いていない部品を探す。"""
    args = ["-ProcId", run.pid, "-Action", action]
    for key, v in (("-Name", name), ("-Class", cls), ("-Value", value)):
        if v:
            args += [key, v]
    return _pwsh("uia.ps1", *args)


def press(run: Run, name: str, timeout: float = 30):
    """名前が name のボタンが出るのを待って押す。"""
    end = time.time() + timeout
    while True:
        try:
            return uia(run, "invoke", name)
        except RuntimeError:
            if time.time() > end:
                raise
            time.sleep(0.5)


def seal(run: Run):
    press(run, "この内容で固め直す")
    wait_log(run, "greet id=")


def type_and_send(run: Run, text: str):
    """会話の窓に打って「送信」を押す。返事は待たない。"""
    uia(run, "set", cls="QLineEdit", value=text)
    uia(run, "invoke", "送信")


def send(run: Run, text: str, timeout: float = 180) -> int:
    """打って送り、返事の保存を待つ。返事の番号を返す。"""
    n = len(lines_of(run, "reply id=")) - len(lines_of(run, "poke reply id="))
    type_and_send(run, text)
    return int(wait_log(run, r"(?<!poke )(?<!trial )reply id=", n + 1, timeout).split("reply id=")[1].split()[0])


# ── 窓（マウスとキーボードを動かさない合図と、窓だけの写し） ──

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
ctypes.windll.shcore.SetProcessDpiAwareness(2)  # 窓の大きさを実の画素で読む
for f, res, argtypes in (("GetWindowDC", wintypes.HDC, [wintypes.HWND]),
                         ("GetWindowLongPtrW", ctypes.c_ssize_t, [wintypes.HWND, ctypes.c_int]),
                         ("GetForegroundWindow", wintypes.HWND, []),
                         ("PostMessageW", wintypes.BOOL, [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]),
                         ("PrintWindow", wintypes.BOOL, [wintypes.HWND, wintypes.HDC, wintypes.UINT]),
                         ("ReleaseDC", ctypes.c_int, [wintypes.HWND, wintypes.HDC]),
                         ("SetWindowPos", wintypes.BOOL, [wintypes.HWND, wintypes.HWND] + [ctypes.c_int] * 4 + [wintypes.UINT])):
    getattr(user32, f).restype, getattr(user32, f).argtypes = res, argtypes
for f, res, argtypes in (("CreateCompatibleDC", wintypes.HDC, [wintypes.HDC]),
                         ("CreateCompatibleBitmap", wintypes.HBITMAP, [wintypes.HDC, ctypes.c_int, ctypes.c_int]),
                         ("SelectObject", wintypes.HGDIOBJ, [wintypes.HDC, wintypes.HGDIOBJ]),
                         ("GetDIBits", ctypes.c_int, [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                                                      ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]),
                         ("DeleteObject", wintypes.BOOL, [wintypes.HGDIOBJ]), ("DeleteDC", wintypes.BOOL, [wintypes.HDC])):
    getattr(gdi32, f).restype, getattr(gdi32, f).argtypes = res, argtypes


def owner(hwnd) -> int:
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
    return pid.value


def windows(run: Run) -> list[tuple[int, str]]:
    """本アプリの見えている窓の (ハンドル, 題)。手前から順。メニューの題は空。"""
    out = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def each(h, _):
        if owner(h) == run.pid and user32.IsWindowVisible(h):
            title = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(wintypes.HWND(h), title, 256)
            out.append((h, title.value))
        return True

    user32.EnumWindows(each, 0)
    return out


def chat(run: Run) -> int:
    """会話の窓。題の「Utsushimi」は問いの小窓と同じなので、枠の無い（WS_CAPTION が無い）方を選ぶ。"""
    return next(h for h, t in windows(run) if t == "Utsushimi" and not user32.GetWindowLongPtrW(h, -16) & 0xC00000 == 0xC00000)


def rect(hwnd) -> tuple[int, int, int, int]:
    """窓の矩形（左, 上, 幅, 高さ）。実の画素。"""
    r = wintypes.RECT()
    user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(r))
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def scale(hwnd) -> float:
    return user32.GetDpiForWindow(wintypes.HWND(hwnd)) / 96


def click(run: Run, x: int, y: int):
    """会話の窓の中の (x, y)（Qt の論理座標）を左ボタンで押して離す。マウスは動かさない。上の帯へは送らない。"""
    hwnd = chat(run)
    assert owner(hwnd) == run.pid
    s = scale(hwnd)
    _, _, w, h = rect(hwnd)
    assert not (EDGE <= y < 45 and EDGE <= x < w / s - EDGE), "上の帯"
    at = int((y + 0.5) * s) << 16 | int((x + 0.5) * s)
    user32.PostMessageW(hwnd, 0x0201, 1, at)  # WM_LBUTTONDOWN（MK_LBUTTON）
    user32.PostMessageW(hwnd, 0x0202, 0, at)  # WM_LBUTTONUP


def poke(run: Run, side: str):
    """窓の縁（top・bottom・left・right）の真ん中を突っつく。"""
    hwnd = chat(run)
    _, _, w, h = rect(hwnd)
    w, h = round(w / scale(hwnd)), round(h / scale(hwnd))
    click(run, *{"top": (w // 2, 3), "bottom": (w // 2, h - 4), "left": (3, h // 2), "right": (w - 4, h // 2)}[side])


def wheel(run: Run, notches: int):
    """会話の欄の上でホイールを回す合図を送る（正で上へ）。マウスは動かさない。"""
    hwnd = chat(run)
    assert owner(hwnd) == run.pid
    left, top, w, h = rect(hwnd)
    at = ((top + h // 2) & 0xFFFF) << 16 | ((left + w // 2) & 0xFFFF)
    for _ in range(abs(notches)):
        user32.PostMessageW(hwnd, 0x020A, ((120 if notches > 0 else -120) & 0xFFFF) << 16, at)  # WM_MOUSEWHEEL


def move(run: Run, x: int, y: int):
    """会話の窓を外から動かす（実の画素）。大きさ・重なり・前面は変えない。"""
    hwnd = chat(run)
    assert owner(hwnd) == run.pid
    user32.SetWindowPos(hwnd, None, x, y, 0, 0, 0x0001 | 0x0004 | 0x0010)


def is_topmost(run: Run) -> bool:
    return bool(user32.GetWindowLongPtrW(chat(run), -20) & 0x8)  # GWL_EXSTYLE の WS_EX_TOPMOST


def foreground() -> tuple[int, int]:
    """前面の窓の (ハンドル, プロセス番号)。"""
    h = user32.GetForegroundWindow() or 0
    return h, owner(h)


def shot(run: Run, path: Path, hwnd: int | None = None):
    """窓だけを写す（PrintWindow。ほかの窓の中身は写らない）。"""
    from PySide6.QtGui import QImage
    hwnd = hwnd or chat(run)
    _, _, w, h = rect(hwnd)
    dc = user32.GetWindowDC(hwnd)
    mem = gdi32.CreateCompatibleDC(dc)
    bmp = gdi32.CreateCompatibleBitmap(dc, w, h)
    gdi32.SelectObject(mem, bmp)
    user32.PrintWindow(hwnd, mem, 2)  # PW_RENDERFULLCONTENT
    header = (ctypes.c_int32 * 10)(40, w, -h, 1 | 32 << 16)  # BITMAPINFOHEADER：上から下へ並ぶ 32 ビット
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mem, bmp, 0, h, buf, header, 0)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(hwnd, dc)
    path.parent.mkdir(parents=True, exist_ok=True)
    assert QImage(buf.raw, w, h, w * 4, QImage.Format_RGB32).save(str(path))


# ── トレイ（本物のマウスを動かす。主人が PC から離れている間だけ） ──


def tray(run: Run, action: str, label: str = "") -> str:
    """action は open・click・invoke（tray.ps1）。確かめの本アプリのほかに本アプリが動いていれば、押さずに止まる。"""
    others = subprocess.run(
        ["pwsh", "-NoProfile", "-Command",
         f"$me = {run.pid}; $up = (Get-CimInstance Win32_Process -Filter \"ProcessId=$me\").ParentProcessId; "
         "Get-CimInstance Win32_Process | Where-Object { $_.Name -like 'python*' -and $_.CommandLine -like '*-m utsushimi*' "
         "-and $_.ProcessId -notin $me, $up } | ForEach-Object { $_.ProcessId }"],
        capture_output=True, text=True, encoding="utf-8", check=True).stdout.split()
    if others:
        raise RuntimeError(f"ほかの本アプリが動いているので、トレイを押さない：{others}")
    return _pwsh("tray.ps1", "-ProcId", run.pid, "-Action", action, *(["-Label", label] if label else []))
