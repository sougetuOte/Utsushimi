"""棚：作り直しても前のキャラを失わないように、キャラを人格と記憶ごとしまい、しまったキャラや写しから戻す（T10。BH-40）。

棚は置き場の中の `shelf/`。しまったキャラ1体につき、しまった日時の名前のフォルダを1つ作り、中は置き場と同じ並びの
`utsushimi.db`・`persona/` と、棚の札 `shelf.json`。設定とログは主人の物なので、キャラと一緒に動かさない。
核のスレッドだけが、DB を閉じてから呼ぶ。棚へは同じドライブの中の名前の付け替えで移す（写さない）。
本アプリが消すのは、棚から戻した後の空の棚のフォルダと、発言の無い作りかけの DB だけ。
"""
import json
import shutil
from datetime import datetime, timedelta
from importlib.metadata import version
from pathlib import Path

from . import DATA, backup, persona

ROOT = DATA / "shelf"
LABEL = "shelf.json"
TMP = ".tmp"
ITEMS = ("utsushimi.db", "persona")  # キャラと一緒に動かす物


def put_away(reason: str, name: str, counts: dict[str, int]) -> str:
    """置き場のキャラを棚へ移し、棚のフォルダの名前を返す。途中で失敗したら移した物を置き場へ戻して例外を上げる。"""
    for extra in ("utsushimi.db-wal", "utsushimi.db-shm"):
        if (DATA / extra).exists():  # 閉じ方が足りない。DB だけ移すと -wal の発言を置き去りにする
            raise FileExistsError(extra)
    ROOT.mkdir(exist_ok=True)
    at = now = datetime.now()
    while (ROOT / f"{now:%Y%m%d-%H%M%S}").exists() or (ROOT / f"{now:%Y%m%d-%H%M%S}{TMP}").exists():
        now += timedelta(seconds=1)  # 同じ秒に2つ目をしまった（フォルダの名前だけ進める）
    folder = f"{now:%Y%m%d-%H%M%S}"
    tmp = ROOT / (folder + TMP)
    label = {
        "at": at.isoformat(timespec="milliseconds"),
        "reason": reason,
        "name": name,
        "utterances": counts["utterances"],
        "diaries": counts["diaries"],
        "persona": persona.hashes(DATA / "persona"),
        "version": version("utsushimi"),
    }
    tmp.mkdir()
    moved = []
    try:
        for item in ITEMS:
            if (DATA / item).exists():
                (DATA / item).rename(tmp / item)
                moved.append(item)
        (tmp / LABEL).write_text(json.dumps(label, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.rename(ROOT / folder)
    except OSError:
        _move_back(tmp, moved)
        raise
    return folder


def take_out(folder: str):
    """棚のフォルダのキャラを置き場へ移し、空になった棚のフォルダ（札を含む）を消す。失敗したら移した物を棚へ戻して例外を上げる。"""
    src = ROOT / folder
    moved = []
    try:
        for item in ITEMS:
            if (src / item).exists():
                (src / item).rename(DATA / item)
                moved.append(item)
    except OSError:
        for item in moved:
            (DATA / item).rename(src / item)
        raise
    (src / LABEL).unlink()
    src.rmdir()  # 空でなければ消えずに例外になる（棚に知らない物があれば残す）


def copy_from_backup(folder: str, config: dict):
    """写しのフォルダから `utsushimi.db`・`persona/` を置き場へ写す。写しには触れない。失敗したら写した物を消して例外を上げる。"""
    src = backup.place(config) / folder
    try:
        shutil.copy2(src / "utsushimi.db", DATA / "utsushimi.db")
        shutil.copytree(src / "persona", DATA / "persona")
    except OSError:
        (DATA / "utsushimi.db").unlink(missing_ok=True)
        shutil.rmtree(DATA / "persona", ignore_errors=True)
        raise


def discard_empty():
    """発言の無い作りかけの DB を消す（本アプリがその起動か入れ替えで作った空の DB だけが当たる）。"""
    (DATA / "utsushimi.db").unlink()


def _move_back(tmp: Path, moved: list[str]):
    """しまう途中の失敗：移した物を置き場へ戻し、作りかけの棚のフォルダを片づける（中に物が残っていれば消さない）。"""
    for item in moved:
        (tmp / item).rename(DATA / item)
    (tmp / LABEL).unlink(missing_ok=True)
    tmp.rmdir()


def entries(config: dict) -> list[dict]:
    """一覧の中身：棚のキャラと写しを、それぞれ新しい順に。読めない物は ok=False。"""
    out = []
    if ROOT.is_dir():
        for p in sorted(ROOT.iterdir(), reverse=True):
            if p.is_dir() and backup.NAME.fullmatch(p.name):
                out.append(_entry("shelf", p, LABEL))
    root = backup.place(config)
    try:
        folders = sorted(root.iterdir(), reverse=True) if root.is_dir() else []
    except OSError:
        folders = []
    for p in folders:
        if p.is_dir() and backup.NAME.fullmatch(p.name) and (p / "backup.json").is_file():
            out.append(_entry("backup", p, "backup.json"))
    return out


def _entry(source: str, path: Path, label_file: str) -> dict:
    at = datetime.strptime(path.name, "%Y%m%d-%H%M%S").strftime("%Y-%m-%d %H:%M")
    entry = {"source": source, "folder": path.name, "at": at, "ok": False, "name": "", "utterances": 0, "diaries": 0}
    try:
        label = json.loads((path / label_file).read_text(encoding="utf-8"))
        if source == "shelf":
            name = label["name"]
        else:  # 写しの名前は、写しの core.md の C1 から
            name = persona._sections((path / "persona" / "core.md").read_text(encoding="utf-8"))["C1"].splitlines()[0]
        if not (path / "utsushimi.db").is_file():
            raise FileNotFoundError("utsushimi.db")
        entry.update(ok=True, name=name.strip(), utterances=int(label["utterances"]), diaries=int(label["diaries"]))
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        pass
    return entry
