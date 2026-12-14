"""写し：人格のファイルと記憶（utsushimi.db）と設定と棚（T10）を、日時の名前のフォルダへ写す（T9。N-1・禁則「記憶を失わない」）。

核のスレッドだけが呼ぶ。元の置き場には読むだけで、書くのは写しの置き場の中だけ。
写しの置き場で消すのは、名前が日時の形で `backup.json` を持つフォルダ（古い写し）と、作りかけのフォルダだけ。
"""
import hashlib
import json
import logging
import re
import shutil
import sqlite3
import time
from datetime import date, datetime, timedelta
from importlib.metadata import version
from pathlib import Path

from . import DATA

log = logging.getLogger("utsushimi")

KEEP = 14  # 残す数の既定
NAME = re.compile(r"\d{8}-\d{6}")  # 写しのフォルダの名前（YYYYMMDD-HHMMSS）
TMP = ".tmp"  # 作りかけのフォルダの名前の末尾
PERSONA_FILES = ("core.md", "style.md", "origin.md")
COUNTED = ("utterances", "diaries", "lifecycle")


def place(config: dict) -> Path:
    """写しの置き場。`[backup] dir` が空なら、置き場の隣の `<置き場の名前>-backup`。"""
    d = config["backup"]["dir"]
    # 相対パスは本アプリの作業フォルダから数える。読み取り専用で開く URI は絶対パスでしか作れない
    return (Path(d) if d else DATA.parent / f"{DATA.name}-backup").absolute()


def take(config: dict, trigger: str, protect: str | None = None) -> str | None:
    """写しを1つ取り、確かめが通ったら古い写しを片づける。失敗したら理由を返す（成功なら None）。

    protect は片づけで消さない写しの名前（写しから戻すときに、戻す写しを消さない）。
    """
    t0 = time.monotonic()
    root = place(config)
    tmp = None
    try:
        root.mkdir(parents=True, exist_ok=True)
        for old in root.iterdir():  # 前の起動が残した作りかけ
            if old.is_dir() and old.name.endswith(TMP) and NAME.fullmatch(old.name[:-len(TMP)]):
                shutil.rmtree(old)
        now = datetime.now()
        while (root / f"{now:%Y%m%d-%H%M%S}").exists() or (root / f"{now:%Y%m%d-%H%M%S}{TMP}").exists():
            now += timedelta(seconds=1)  # 同じ秒に2つ目を取った
        name = f"{now:%Y%m%d-%H%M%S}"
        tmp = root / (name + TMP)
        tmp.mkdir()
        counts = _copy_db(DATA / "utsushimi.db", tmp / "utsushimi.db")
        (tmp / "persona").mkdir()
        for f in PERSONA_FILES:
            if (DATA / "persona" / f).exists():
                shutil.copy2(DATA / "persona" / f, tmp / "persona" / f)
        shutil.copy2(DATA / "config.toml", tmp / "config.toml")
        shelf = 0
        if (DATA / "shelf").is_dir():  # 棚の DB は閉じているので、ファイルとして丸ごと写す（T10）
            shutil.copytree(DATA / "shelf", tmp / "shelf")
            shelf = sum(1 for p in (DATA / "shelf").iterdir() if p.is_dir() and NAME.fullmatch(p.name))
        if not _verify(tmp / "utsushimi.db", counts["utterances"]):
            shutil.rmtree(tmp)  # 確かめに落ちた写しは、作りかけのまま消す
            log.warning("backup failed trigger=%s reason=verify", trigger)
            return "verify"
        label = {
            "at": now.isoformat(timespec="milliseconds"),
            "trigger": trigger,
            "utterances": counts["utterances"],
            "diaries": counts["diaries"],
            # キャラ作りの途中で入れ替えるとき（T10）は人格のファイルが無いので、ある分だけ
            "persona": {f: hashlib.sha256((tmp / "persona" / f).read_bytes()).hexdigest()
                        for f in ("core.md", "style.md") if (tmp / "persona" / f).exists()},
            "version": version("utsushimi"),
        }
        (tmp / "backup.json").write_text(json.dumps(label, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.rename(root / name)
    except (OSError, sqlite3.Error) as e:
        if tmp is not None and tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
        log.warning("backup failed trigger=%s reason=%s", trigger, type(e).__name__)
        return type(e).__name__
    log.info("backup done trigger=%s name=%s ms=%d utterances=%d diaries=%d lifecycle=%d shelf=%d", trigger, name,
             (time.monotonic() - t0) * 1000, counts["utterances"], counts["diaries"], counts["lifecycle"], shelf)
    # 古い写しを消すのは、新しい写しの確かめが通った後だけ
    try:
        prune(root, _keep(config), name, protect)
    except OSError as e:
        log.warning("backup prune failed reason=%s", type(e).__name__)
    return None


def _copy_db(src: Path, dst: Path) -> dict[str, int]:
    """SQLite の写しの機能で1ファイルにする。元の `-wal` にある発言も入る。写しは journal_mode を DELETE にして閉じる。"""
    source = sqlite3.connect(src)
    try:
        target = sqlite3.connect(dst)
        try:
            source.backup(target)
            target.execute("PRAGMA journal_mode=DELETE").fetchone()
        finally:
            target.close()
        # 前の版で作った DB には、まだ無い表がある（T3 の DB に diaries は無い）。核が開くときに足すので、ここでは0件と数える
        tables = {row[0] for row in source.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        return {t: source.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] if t in tables else 0 for t in COUNTED}
    finally:
        source.close()


def _verify(path: Path, utterances: int) -> bool:
    """写しの DB を読み取り専用で開き、壊れておらず、発言の数が元と同じかを見る。"""
    db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
    try:
        ok = db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        n = db.execute("SELECT COUNT(*) FROM utterances").fetchone()[0]
    except sqlite3.DatabaseError:
        return False
    finally:
        db.close()
    return ok and n == utterances


def _keep(config: dict) -> int:
    value = config["backup"]["keep"]
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        log.warning("backup keep invalid value=%s", value)
        return KEEP
    return value


def prune(root: Path, keep: int, fresh: str, protect: str | None = None):
    """新しい方から keep 個と、今日を含めて直近 keep 日の各日の最初の1個を残し、ほかの写しを消す。
    できたばかりの写しと、protect の写しは消さない。"""
    names = sorted(p.name for p in root.iterdir()
                   if p.is_dir() and NAME.fullmatch(p.name) and (p / "backup.json").is_file())
    kept = set(names[-keep:]) | {fresh, protect}
    firsts = {}
    for n in names:
        firsts.setdefault(n[:8], n)
    today = date.today()
    for i in range(keep):
        day = f"{today - timedelta(days=i):%Y%m%d}"
        if day in firsts:
            kept.add(firsts[day])
    for n in names:
        if n not in kept:
            shutil.rmtree(root / n)
            log.info("backup pruned name=%s", n)
