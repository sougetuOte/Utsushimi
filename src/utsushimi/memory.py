"""記憶：SQLite（ADR 0002）。接続は核のスレッドだけが持つ（ADR 0004）。

会話の記録・日記・主人についての履歴・承認された関係の変化は「足す」口だけを持ち、書き換える口を持たない（design.md §2）。
時刻は `_now()` と同じ ISO 形式の文字列で渡し、文字列のまま比べる。
"""
import sqlite3
from datetime import datetime
from pathlib import Path

FACT_ITEM = 30    # 主人についての項目の長さの上限（字）
FACT_VALUE = 200  # 主人についての値の長さの上限（字）

SCHEMA = """
CREATE TABLE IF NOT EXISTS utterances(
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    speaker TEXT NOT NULL,   -- master / companion
    body TEXT NOT NULL,
    kind TEXT NOT NULL       -- dialogue / trial（キャラ作りのお試し）/ poke（突っつきへの反応）
);
CREATE TABLE IF NOT EXISTS lifecycle(
    id INTEGER PRIMARY KEY,
    pid INTEGER NOT NULL,
    started_at TEXT NOT NULL,
    ended_at TEXT,
    via TEXT,
    version TEXT             -- 起動した本体の版（T11。T10 までの本体で記録した行は空）
);
CREATE TABLE IF NOT EXISTS diaries(
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL UNIQUE,  -- 同じ日を2度作らない（Bug-5）
    body TEXT NOT NULL,
    at TEXT NOT NULL
);
CREATE VIRTUAL TABLE IF NOT EXISTS utterances_fts USING fts5(
    body, content='utterances', content_rowid='id', tokenize='trigram');
CREATE TRIGGER IF NOT EXISTS utterances_fts_add AFTER INSERT ON utterances BEGIN
    INSERT INTO utterances_fts(rowid, body) VALUES (new.id, new.body);
END;
CREATE TABLE IF NOT EXISTS persona_seal(
    id INTEGER PRIMARY KEY,
    at TEXT NOT NULL,
    core_sha TEXT NOT NULL,
    style_sha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS master_facts(
    id INTEGER PRIMARY KEY,
    item TEXT NOT NULL UNIQUE,
    value TEXT NOT NULL,
    source TEXT NOT NULL,    -- conversation（会話から）/ master（主人が小窓で書いた）
    utterance INTEGER,       -- 根拠の発言の番号。主人が書いたものは空
    at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS master_facts_history(
    id INTEGER PRIMARY KEY,
    item TEXT NOT NULL,
    value TEXT NOT NULL,
    source TEXT NOT NULL,
    utterance INTEGER,
    at TEXT NOT NULL,
    moved_at TEXT NOT NULL,
    why TEXT NOT NULL        -- replaced（新しい値に替わった）/ removed（主人が外した）
);
CREATE TABLE IF NOT EXISTS trend_proposals(
    id INTEGER PRIMARY KEY,
    date TEXT NOT NULL,      -- 提案した日（1日の区切りで数えた日付）
    body TEXT NOT NULL,
    state TEXT NOT NULL,     -- pending / approved / dismissed
    at TEXT NOT NULL,
    decided_at TEXT
);
CREATE TABLE IF NOT EXISTS trends(
    id INTEGER PRIMARY KEY,
    proposal INTEGER NOT NULL UNIQUE,
    body TEXT NOT NULL,
    at TEXT NOT NULL         -- 主人が承認した時刻
);
"""


def _now():
    return datetime.now().isoformat(timespec="milliseconds")


class Memory:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        indexed = self.db.execute("SELECT 1 FROM sqlite_master WHERE name = 'utterances_fts'").fetchone()
        self.db.executescript(SCHEMA)
        if "version" not in {r[1] for r in self.db.execute("PRAGMA table_info(lifecycle)")}:
            self.db.execute("ALTER TABLE lifecycle ADD COLUMN version TEXT")  # T10 までの本体で作った DB
        if not indexed:  # T4 より前に作った DB：それまでの発言も検索に入れる
            self.db.execute("INSERT INTO utterances_fts(utterances_fts) VALUES('rebuild')")
        self.db.commit()
        self.session = None

    def begin_session(self, pid: int, version: str) -> tuple[str, str | None]:
        """起動を今の本体の版で記録し、前回の終わり方（clean / unclean / none）と前回の版を返す。

        前回の版は、前の行が無ければ None、前の行に版が無ければ（T10 までの本体の行）空の文字列。
        """
        row = self.db.execute("SELECT ended_at, version FROM lifecycle ORDER BY id DESC LIMIT 1").fetchone()
        prev = "none" if row is None else ("clean" if row[0] else "unclean")
        cur = self.db.execute("INSERT INTO lifecycle(pid, started_at, version) VALUES(?, ?, ?)", (pid, _now(), version))
        self.db.commit()
        self.session = cur.lastrowid
        return prev, None if row is None else (row[1] or "")

    def end_session(self, via: str):
        self.db.execute("UPDATE lifecycle SET ended_at = ?, via = ? WHERE id = ?", (_now(), via, self.session))
        self.db.commit()

    def add_utterance(self, speaker: str, body: str, kind: str = "dialogue") -> int:
        """1発言を足して、その場でコミットする（記憶を失わない）。"""
        cur = self.db.execute(
            "INSERT INTO utterances(at, speaker, body, kind) VALUES(?, ?, ?, ?)", (_now(), speaker, body, kind))
        self.db.commit()
        return cur.lastrowid

    def utterances(self, limit: int | None = None, kind: str = "dialogue", after: int = 0) -> list[tuple[str, str]]:
        """古い順の (speaker, body)。種類が kind で、番号が after より後のものだけ。limit を渡すと直近の limit 件。"""
        if limit is None:
            rows = self.db.execute("SELECT speaker, body FROM utterances WHERE kind = ? AND id > ? ORDER BY id",
                                   (kind, after)).fetchall()
        else:
            rows = self.db.execute(
                "SELECT speaker, body FROM utterances WHERE kind = ? AND id > ? ORDER BY id DESC LIMIT ?",
                (kind, after, limit)).fetchall()[::-1]
        return rows

    def since(self, start: str, end: str | None = None) -> list[tuple[int, str, str]]:
        """時刻が start 以降（end があれば end より前）の dialogue の発言。古い順の (番号, speaker, body)。"""
        return self.db.execute(
            "SELECT id, speaker, body FROM utterances WHERE kind = 'dialogue' AND at >= ? AND at < ? ORDER BY id",
            (start, end or "9999")).fetchall()

    def talk(self, start: str) -> list[tuple[str, str, str]]:
        """時刻が start 以降の会話と突っつきの反応（今日の文脈に入れる物）。古い順の (kind, speaker, body)。"""
        return self.db.execute(
            "SELECT kind, speaker, body FROM utterances WHERE kind IN ('dialogue', 'poke') AND at >= ? ORDER BY id",
            (start,)).fetchall()

    def recall(self, query: str, before: str, limit: int) -> list[tuple[int, str, str, str]]:
        """FTS5 で、時刻が before より前の dialogue の発言を bm25 の上位 limit 件引く。番号の古い順の (番号, at, speaker, body)。"""
        rows = self.db.execute(
            "SELECT u.id, u.at, u.speaker, u.body FROM utterances_fts JOIN utterances u ON u.id = utterances_fts.rowid"
            " WHERE utterances_fts MATCH ? AND u.kind = 'dialogue' AND u.at < ? ORDER BY utterances_fts.rank LIMIT ?",
            (query, before, limit)).fetchall()
        return sorted(rows)

    def missing_diary(self, shift: str, before: str) -> str | None:
        """時刻が before より前の dialogue の発言があって、日記の無い日のうち最も古い日付。

        shift は発言の時刻から1日の区切りを引く SQLite の修飾子（例 '-0 minutes'）。
        """
        row = self.db.execute(
            "SELECT DISTINCT date(at, ?) AS d FROM utterances WHERE kind = 'dialogue' AND at < ?"
            " AND d NOT IN (SELECT date FROM diaries) ORDER BY d LIMIT 1", (shift, before)).fetchone()
        return row and row[0]

    def add_diary(self, date: str, body: str) -> bool:
        """日記を1日分足す。その日の日記がすでにあれば足さずに False を返す。"""
        cur = self.db.execute("INSERT OR IGNORE INTO diaries(date, body, at) VALUES(?, ?, ?)", (date, body, _now()))
        self.db.commit()
        return cur.rowcount == 1

    def has_diary(self, date: str) -> bool:
        return self.db.execute("SELECT 1 FROM diaries WHERE date = ?", (date,)).fetchone() is not None

    def diaries(self, before: str, limit: int) -> list[tuple[str, str]]:
        """日付が before より前の日記の直近 limit 件。日付の古い順の (date, body)。"""
        rows = self.db.execute("SELECT date, body FROM diaries WHERE date < ? ORDER BY date DESC LIMIT ?",
                               (before, limit)).fetchall()
        return rows[::-1]

    # ── 裏の判定の材料（design.md §4.2 の 6） ──

    def utterance(self, uid: int) -> tuple[str, str]:
        """番号 uid の発言の (at, body)。"""
        return self.db.execute("SELECT at, body FROM utterances WHERE id = ?", (uid,)).fetchone()

    def said_before(self, uid: int) -> str | None:
        """番号 uid の直前の、相棒の発言（種類 dialogue。挨拶を含む）。"""
        row = self.db.execute(
            "SELECT body FROM utterances WHERE kind = 'dialogue' AND speaker = 'companion' AND id < ?"
            " ORDER BY id DESC LIMIT 1", (uid,)).fetchone()
        return row and row[0]

    def master_count(self, uid: int) -> int:
        """番号 uid の発言が、主人の会話の発言（種類 dialogue）の何番目か。"""
        return self.db.execute("SELECT COUNT(*) FROM utterances WHERE kind = 'dialogue' AND speaker = 'master' AND id <= ?",
                               (uid,)).fetchone()[0]

    def exchange(self, uid: int, rid: int, n: int) -> list[tuple[str, str]]:
        """番号 uid までの主人の発言 n 個と、その間から返事 rid までの会話。古い順の (speaker, body)。"""
        first = self.db.execute(
            "SELECT id FROM utterances WHERE kind = 'dialogue' AND speaker = 'master' AND id <= ?"
            " ORDER BY id DESC LIMIT 1 OFFSET ?", (uid, n - 1)).fetchone()[0]
        return self.db.execute(
            "SELECT speaker, body FROM utterances WHERE kind = 'dialogue' AND id BETWEEN ? AND ? ORDER BY id",
            (first, rid)).fetchall()

    # ── 主人について（BH-18・BH-20） ──

    def facts(self) -> list[tuple[str, str, str]]:
        """今ある全件。足した順の (item, value, source)。"""
        return self.db.execute("SELECT item, value, source FROM master_facts ORDER BY id").fetchall()

    def set_fact(self, item: str, value: str, source: str, uid: int | None = None) -> tuple[int, int | None, str | None]:
        """項目を足すか、古い値を履歴に移してから上書きする。(項目の番号, 移した履歴の番号, 書かなかったわけ) を返す。

        書かないのは、同じ値のとき（same）と、会話の発言 uid より後に主人が小窓で書いた値があるとき（newer）。
        """
        row = self.db.execute("SELECT id, value, source, at FROM master_facts WHERE item = ?", (item,)).fetchone()
        if row and row[1] == value:
            return row[0], None, "same"
        if row and source == "conversation" and row[2] == "master" and row[3] > self.utterance(uid)[0]:
            return row[0], None, "newer"
        with self.db:
            if row:
                moved = self._move_fact(row[0], "replaced")
                self.db.execute("UPDATE master_facts SET value = ?, source = ?, utterance = ?, at = ? WHERE id = ?",
                                (value, source, uid, _now(), row[0]))
                return row[0], moved, None
            cur = self.db.execute("INSERT INTO master_facts(item, value, source, utterance, at) VALUES(?, ?, ?, ?, ?)",
                                  (item, value, source, uid, _now()))
            return cur.lastrowid, None, None

    def remove_fact(self, item: str) -> int | None:
        """項目を外す。値は履歴に残る。履歴の番号を返す（その項目が無ければ None）。"""
        row = self.db.execute("SELECT id FROM master_facts WHERE item = ?", (item,)).fetchone()
        if row is None:
            return None
        with self.db:
            moved = self._move_fact(row[0], "removed")
            self.db.execute("DELETE FROM master_facts WHERE id = ?", row)
        return moved

    def _move_fact(self, fact: int, why: str) -> int:
        return self.db.execute(
            "INSERT INTO master_facts_history(item, value, source, utterance, at, moved_at, why)"
            " SELECT item, value, source, utterance, at, ?, ? FROM master_facts WHERE id = ?", (_now(), why, fact)).lastrowid

    # ── 関係の変化（BH-22）。trends に足す口は approve だけ ──

    def pending_proposal(self) -> tuple[int, str] | None:
        """主人がまだ決めていない提案の (番号, 本文)。"""
        return self.db.execute("SELECT id, body FROM trend_proposals WHERE state = 'pending'").fetchone()

    def proposed_on(self, date: str) -> bool:
        return self.db.execute("SELECT 1 FROM trend_proposals WHERE date = ?", (date,)).fetchone() is not None

    def add_proposal(self, date: str, body: str) -> int:
        with self.db:
            return self.db.execute("INSERT INTO trend_proposals(date, body, state, at) VALUES(?, ?, 'pending', ?)",
                                   (date, body, _now())).lastrowid

    def dismissed(self) -> list[str]:
        """見送った提案の本文。"""
        return [r[0] for r in self.db.execute("SELECT body FROM trend_proposals WHERE state = 'dismissed' ORDER BY id")]

    def approve(self, proposal: int) -> int | None:
        """主人が承認した：提案の本文をそのまま trends に足す。保留でなければ何もせず None。"""
        with self.db:
            if not self._decide(proposal, "approved"):
                return None
            return self.db.execute("INSERT INTO trends(proposal, body, at) SELECT id, body, decided_at FROM trend_proposals"
                                   " WHERE id = ?", (proposal,)).lastrowid

    def dismiss(self, proposal: int) -> bool:
        """主人が見送った。保留でなければ何もせず False。"""
        with self.db:
            return self._decide(proposal, "dismissed")

    def _decide(self, proposal: int, state: str) -> bool:
        return self.db.execute("UPDATE trend_proposals SET state = ?, decided_at = ? WHERE id = ? AND state = 'pending'",
                               (state, _now(), proposal)).rowcount == 1

    def trends(self) -> list[str]:
        """承認された関係の変化の本文。承認した順。"""
        return [r[0] for r in self.db.execute("SELECT body FROM trends ORDER BY id")]

    def last_id(self) -> int:
        return self.db.execute("SELECT COALESCE(MAX(id), 0) FROM utterances").fetchone()[0]

    def last_seal(self) -> dict[str, str] | None:
        """最後に固めたときのハッシュ。まだ固めていなければ None。"""
        row = self.db.execute("SELECT core_sha, style_sha FROM persona_seal ORDER BY id DESC LIMIT 1").fetchone()
        return None if row is None else {"core.md": row[0], "style.md": row[1]}

    def add_seal(self, hashes: dict[str, str]):
        """固め直しは行を足すだけ（前の封は残る）。"""
        self.db.execute("INSERT INTO persona_seal(at, core_sha, style_sha) VALUES(?, ?, ?)",
                        (_now(), hashes["core.md"], hashes["style.md"]))
        self.db.commit()

    def counts(self) -> dict[str, int]:
        """発言（お試しを含む）と日記の行数（しまう・戻すのログと棚の札に書く）。"""
        return {t: self.db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("utterances", "diaries")}

    def close(self):
        self.db.close()

    def close_for_move(self):
        """棚へ移す前に閉じる。WAL を本体へ戻して journal_mode を DELETE にし、`-wal`・`-shm` を残さない（行は変わらない）。"""
        self.db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
        self.db.execute("PRAGMA journal_mode=DELETE").fetchone()
        self.db.close()
