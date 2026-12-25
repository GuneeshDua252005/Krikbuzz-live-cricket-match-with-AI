"""SQLite persistence layer for users, the demo match, balls, predictions, and chat."""

from contextlib import contextmanager
from datetime import datetime, timezone
import re
import sqlite3
from pathlib import Path
from typing import Any, Iterator

from app.config import settings
from app.security import hash_password


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    """Small synchronous SQLite repository; each operation owns its connection."""

    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path or settings.database_file)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=15, check_same_thread=False)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        """Create tables and seed the demo match plus one configurable admin."""
        with self.connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                    name TEXT NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('fan', 'admin')),
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS matches (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    home_team TEXT NOT NULL,
                    away_team TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_cycle INTEGER NOT NULL DEFAULT 1,
                    current_innings INTEGER NOT NULL DEFAULT 1,
                    innings_runs INTEGER NOT NULL DEFAULT 0,
                    innings_wickets INTEGER NOT NULL DEFAULT 0,
                    innings_legal_balls INTEGER NOT NULL DEFAULT 0,
                    last_seq INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS balls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    match_id TEXT NOT NULL REFERENCES matches(id),
                    seq INTEGER NOT NULL,
                    cycle INTEGER NOT NULL,
                    innings INTEGER NOT NULL,
                    over_number INTEGER NOT NULL,
                    ball_in_over INTEGER NOT NULL,
                    batter TEXT NOT NULL,
                    bowler TEXT NOT NULL,
                    batter_runs INTEGER NOT NULL,
                    extra_runs INTEGER NOT NULL,
                    total_runs INTEGER NOT NULL,
                    extra_type TEXT,
                    legal INTEGER NOT NULL,
                    wicket INTEGER NOT NULL,
                    wicket_type TEXT,
                    commentary TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    UNIQUE(match_id, seq)
                );
                CREATE INDEX IF NOT EXISTS idx_balls_match_seq
                    ON balls(match_id, seq);
                CREATE INDEX IF NOT EXISTS idx_balls_innings_over
                    ON balls(match_id, cycle, innings, over_number);

                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    match_id TEXT NOT NULL REFERENCES matches(id),
                    cycle INTEGER NOT NULL,
                    innings INTEGER NOT NULL,
                    over_number INTEGER NOT NULL,
                    user_id INTEGER NOT NULL REFERENCES users(id),
                    bucket TEXT NOT NULL CHECK(bucket IN ('0-5', '6-10', '11+')),
                    points INTEGER,
                    created_at TEXT NOT NULL,
                    UNIQUE(match_id, cycle, innings, over_number, user_id)
                );
                CREATE INDEX IF NOT EXISTS idx_predictions_leaderboard
                    ON predictions(match_id, user_id, points);

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    match_id TEXT NOT NULL REFERENCES matches(id),
                    user_id INTEGER NOT NULL REFERENCES users(id),
                    user_name TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_chat_match_id
                    ON chat_messages(match_id, id);
                """
            )

            conn.execute(
                """INSERT OR IGNORE INTO matches
                   (id, title, home_team, away_team, status, created_at)
                   VALUES ('demo', 'Krikbuzz Live Demo', 'IND', 'AUS', 'live', ?)""",
                (utc_now(),),
            )

            email = settings.admin_email.strip().lower()
            existing = conn.execute(
                "SELECT id FROM users WHERE email = ?", (email,)
            ).fetchone()
            if not existing:
                conn.execute(
                    """INSERT INTO users
                       (email, name, password_hash, role, created_at)
                       VALUES (?, ?, ?, 'admin', ?)""",
                    (
                        email,
                        settings.admin_name,
                        hash_password(settings.admin_password),
                        utc_now(),
                    ),
                )

    def create_user(self, email: str, name: str, password_hash: str) -> dict[str, Any]:
        with self.connection() as conn:
            cursor = conn.execute(
                """INSERT INTO users(email, name, password_hash, role, created_at)
                   VALUES (?, ?, ?, 'fan', ?)""",
                (email.lower().strip(), name.strip(), password_hash, utc_now()),
            )
            row = conn.execute(
                "SELECT id, email, name, role, created_at FROM users WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
            return dict(row)

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ? COLLATE NOCASE",
                (email.strip(),),
            ).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT id, email, name, role, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None

    def get_match(self, match_id: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            return dict(row) if row else None

    def list_matches(self) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute("SELECT * FROM matches ORDER BY created_at").fetchall()
            return [self._match_summary(conn, dict(row)) for row in rows]

    def match_summary(self, match_id: str) -> dict[str, Any] | None:
        with self.connection() as conn:
            row = conn.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            return self._match_summary(conn, dict(row)) if row else None

    def _match_summary(
        self, conn: sqlite3.Connection, match: dict[str, Any]
    ) -> dict[str, Any]:
        legal_balls = int(match["innings_legal_balls"])
        runs = int(match["innings_runs"])
        overs_text = f"{legal_balls // 6}.{legal_balls % 6}"
        run_rate = round(runs / (legal_balls / 6), 2) if legal_balls else 0.0
        current_innings_balls = conn.execute(
            """SELECT COUNT(*) AS delivery_count, COALESCE(MAX(over_number), 0) AS last_over
               FROM balls WHERE match_id = ? AND cycle = ? AND innings = ?""",
            (match["id"], match["current_cycle"], match["current_innings"]),
        ).fetchone()
        deliveries = int(current_innings_balls["delivery_count"])
        last_over = int(current_innings_balls["last_over"])
        match.update(
            {
                "overs": overs_text,
                "run_rate": run_rate,
                "next_prediction_over": last_over + 1 if deliveries else 1,
                "last_seq": int(match["last_seq"]),
            }
        )
        return match

    def create_ball(self, match_id: str, delivery: dict[str, Any], max_overs: int) -> dict[str, Any]:
        """Insert a delivery, update the innings, settle predictions, and advance innings."""
        with self.connection() as conn:
            match_row = conn.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if not match_row:
                raise ValueError("Match not found")
            match = dict(match_row)
            cycle = int(match["current_cycle"])
            innings = int(match["current_innings"])
            current_runs = int(match["innings_runs"])
            current_wickets = int(match["innings_wickets"])
            legal_balls = int(match["innings_legal_balls"])
            over_number = legal_balls // 6 + 1
            ball_in_over = legal_balls % 6 + 1
            seq = int(match["last_seq"]) + 1
            total_runs = int(delivery["batter_runs"]) + int(delivery["extra_runs"])
            next_runs = current_runs + total_runs
            next_wickets = current_wickets + (1 if delivery["wicket"] else 0)
            next_legal_balls = legal_balls + (1 if delivery["legal"] else 0)
            created_at = utc_now()

            conn.execute(
                """INSERT INTO balls
                   (match_id, seq, cycle, innings, over_number, ball_in_over,
                    batter, bowler, batter_runs, extra_runs, total_runs, extra_type,
                    legal, wicket, wicket_type, commentary, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '', ?)""",
                (
                    match_id,
                    seq,
                    cycle,
                    innings,
                    over_number,
                    ball_in_over,
                    delivery["batter"],
                    delivery["bowler"],
                    int(delivery["batter_runs"]),
                    int(delivery["extra_runs"]),
                    total_runs,
                    delivery.get("extra_type"),
                    1 if delivery["legal"] else 0,
                    1 if delivery["wicket"] else 0,
                    delivery.get("wicket_type"),
                    created_at,
                ),
            )

            over_complete = bool(delivery["legal"] and next_legal_balls % 6 == 0)
            innings_complete = (
                next_wickets >= 10 or next_legal_balls >= max_overs * 6
            )
            if over_complete or innings_complete:
                self._settle_over_predictions(
                    conn, match_id, cycle, innings, over_number
                )

            conn.execute(
                """UPDATE matches SET innings_runs = ?, innings_wickets = ?,
                   innings_legal_balls = ?, last_seq = ? WHERE id = ?""",
                (next_runs, next_wickets, next_legal_balls, seq, match_id),
            )

            ball = {
                "match_id": match_id,
                "seq": seq,
                "cycle": cycle,
                "innings": innings,
                "over": over_number,
                "ball": ball_in_over,
                "batter": delivery["batter"],
                "bowler": delivery["bowler"],
                "batter_runs": int(delivery["batter_runs"]),
                "extra_runs": int(delivery["extra_runs"]),
                "total_runs": total_runs,
                "extra_type": delivery.get("extra_type"),
                "legal": bool(delivery["legal"]),
                "wicket": bool(delivery["wicket"]),
                "wicket_type": delivery.get("wicket_type"),
                "commentary": "",
                "created_at": created_at,
                "scoreboard": {
                    "runs": next_runs,
                    "wickets": next_wickets,
                    "legal_balls": next_legal_balls,
                    "overs": f"{next_legal_balls // 6}.{next_legal_balls % 6}",
                    "run_rate": round(
                        next_runs / (next_legal_balls / 6), 2
                    ) if next_legal_balls else 0.0,
                },
            }

            if innings_complete:
                if innings == 1:
                    conn.execute(
                        """UPDATE matches SET current_innings = 2,
                           innings_runs = 0, innings_wickets = 0,
                           innings_legal_balls = 0 WHERE id = ?""",
                        (match_id,),
                    )
                else:
                    conn.execute(
                        """UPDATE matches SET current_cycle = current_cycle + 1,
                           current_innings = 1, innings_runs = 0,
                           innings_wickets = 0, innings_legal_balls = 0
                           WHERE id = ?""",
                        (match_id,),
                    )
                ball["innings_complete"] = True
            else:
                ball["innings_complete"] = False

            return ball

    @staticmethod
    def _settle_over_predictions(
        conn: sqlite3.Connection,
        match_id: str,
        cycle: int,
        innings: int,
        over_number: int,
    ) -> None:
        """Score predictions: 10 exact, 3 for an adjacent bucket, otherwise 0."""
        total = conn.execute(
            """SELECT COALESCE(SUM(total_runs), 0) AS runs FROM balls
               WHERE match_id = ? AND cycle = ? AND innings = ? AND over_number = ?""",
            (match_id, cycle, innings, over_number),
        ).fetchone()["runs"]
        actual_index = 0 if total <= 5 else 1 if total <= 10 else 2
        buckets = {"0-5": 0, "6-10": 1, "11+": 2}
        predictions = conn.execute(
            """SELECT id, bucket FROM predictions
               WHERE match_id = ? AND cycle = ? AND innings = ?
                 AND over_number = ? AND points IS NULL""",
            (match_id, cycle, innings, over_number),
        ).fetchall()
        for prediction in predictions:
            predicted_index = buckets[prediction["bucket"]]
            points = 10 if predicted_index == actual_index else (
                3 if abs(predicted_index - actual_index) == 1 else 0
            )
            conn.execute(
                "UPDATE predictions SET points = ? WHERE id = ?",
                (points, prediction["id"]),
            )

    def update_commentary(self, match_id: str, seq: int, commentary: str) -> None:
        with self.connection() as conn:
            conn.execute(
                "UPDATE balls SET commentary = ? WHERE match_id = ? AND seq = ?",
                (commentary, match_id, seq),
            )

    def list_balls(self, match_id: str, since: int = 0, limit: int | None = None) -> list[dict[str, Any]]:
        with self.connection() as conn:
            if limit is None:
                rows = conn.execute(
                    "SELECT * FROM balls WHERE match_id = ? AND seq > ? ORDER BY seq ASC",
                    (match_id, since),
                ).fetchall()
            else:
                rows = conn.execute(
                    """SELECT * FROM (
                         SELECT * FROM balls WHERE match_id = ? AND seq > ?
                         ORDER BY seq DESC LIMIT ?
                       ) ORDER BY seq ASC""",
                    (match_id, since, limit),
                ).fetchall()
            return [self._ball_from_row(row) for row in rows]

    @staticmethod
    def _ball_from_row(row: sqlite3.Row) -> dict[str, Any]:
        result = dict(row)
        result["legal"] = bool(result["legal"])
        result["wicket"] = bool(result["wicket"])
        result["over"] = result.pop("over_number")
        result["ball"] = result.pop("ball_in_over")
        return result

    def add_prediction(
        self,
        match_id: str,
        user_id: int,
        innings: int,
        over_number: int,
        bucket: str,
    ) -> dict[str, Any]:
        with self.connection() as conn:
            match = conn.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if not match:
                raise ValueError("Match not found")
            if innings != int(match["current_innings"]):
                raise ValueError("Predictions are accepted only for the active innings")
            latest = conn.execute(
                """SELECT COUNT(*) AS count, COALESCE(MAX(over_number), 0) AS last_over
                   FROM balls WHERE match_id = ? AND cycle = ? AND innings = ?""",
                (match_id, match["current_cycle"], innings),
            ).fetchone()
            next_open_over = int(latest["last_over"]) + 1 if latest["count"] else 1
            if over_number < next_open_over:
                raise ValueError("That over has already started; its prediction is locked")
            if over_number > next_open_over:
                raise ValueError(f"Predict the next unstarted over: {next_open_over}")
            conn.execute(
                """INSERT INTO predictions
                   (match_id, cycle, innings, over_number, user_id, bucket, points, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, NULL, ?)""",
                (
                    match_id,
                    match["current_cycle"],
                    innings,
                    over_number,
                    user_id,
                    bucket,
                    utc_now(),
                ),
            )
            row = conn.execute(
                """SELECT id, match_id, cycle, innings, over_number, bucket, points
                   FROM predictions WHERE match_id = ? AND cycle = ? AND innings = ?
                   AND over_number = ? AND user_id = ?""",
                (match_id, match["current_cycle"], innings, over_number, user_id),
            ).fetchone()
            return dict(row)

    def leaderboard(self, match_id: str) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT u.id AS user_id, u.name,
                          COALESCE(SUM(p.points), 0) AS points,
                          COUNT(p.id) AS predictions,
                          SUM(CASE WHEN p.points = 10 THEN 1 ELSE 0 END) AS exact_hits
                   FROM predictions p JOIN users u ON u.id = p.user_id
                   WHERE p.match_id = ?
                   GROUP BY u.id, u.name
                   ORDER BY points DESC, exact_hits DESC, predictions DESC, u.name ASC""",
                (match_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def add_chat_message(
        self, match_id: str, user_id: int, user_name: str, text: str
    ) -> dict[str, Any]:
        with self.connection() as conn:
            cursor = conn.execute(
                """INSERT INTO chat_messages
                   (match_id, user_id, user_name, text, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (match_id, user_id, user_name, text.strip(), utc_now()),
            )
            row = conn.execute(
                "SELECT * FROM chat_messages WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
            return dict(row)

    def list_chat(self, match_id: str, limit: int = 30) -> list[dict[str, Any]]:
        with self.connection() as conn:
            rows = conn.execute(
                """SELECT * FROM (
                     SELECT * FROM chat_messages WHERE match_id = ?
                     ORDER BY id DESC LIMIT ?
                   ) ORDER BY id ASC""",
                (match_id, limit),
            ).fetchall()
            return [dict(row) for row in rows]

    def ask_facts(self, match_id: str, intent: str) -> dict[str, Any] | None:
        """Return facts directly from stored balls; the LLM never supplies statistics."""
        with self.connection() as conn:
            match_row = conn.execute(
                "SELECT * FROM matches WHERE id = ?", (match_id,)
            ).fetchone()
            if not match_row:
                return None
            match = dict(match_row)
            cycle = int(match["current_cycle"])
            innings = int(match["current_innings"])
            balls = conn.execute(
                """SELECT * FROM balls WHERE match_id = ? AND cycle = ? AND innings = ?
                   ORDER BY seq ASC""",
                (match_id, cycle, innings),
            ).fetchall()
            total_runs = sum(int(row["total_runs"]) for row in balls)
            total_wickets = sum(int(row["wicket"]) for row in balls)
            legal_balls = sum(int(row["legal"]) for row in balls)
            if intent == "top_scorer":
                row = conn.execute(
                    """SELECT batter, SUM(batter_runs) AS runs
                       FROM balls WHERE match_id = ? AND cycle = ? AND innings = ?
                       GROUP BY batter ORDER BY runs DESC, batter ASC LIMIT 1""",
                    (match_id, cycle, innings),
                ).fetchone()
                return dict(row) if row else None
            if intent == "top_bowler":
                row = conn.execute(
                    """SELECT bowler, SUM(wicket) AS wickets
                       FROM balls WHERE match_id = ? AND cycle = ? AND innings = ?
                       GROUP BY bowler ORDER BY wickets DESC, bowler ASC LIMIT 1""",
                    (match_id, cycle, innings),
                ).fetchone()
                return dict(row) if row else None
            if intent == "last_ball":
                row = conn.execute(
                    """SELECT seq, over_number, ball_in_over, batter, bowler,
                              total_runs, wicket, extra_type
                       FROM balls WHERE match_id = ? AND cycle = ? AND innings = ?
                       ORDER BY seq DESC LIMIT 1""",
                    (match_id, cycle, innings),
                ).fetchone()
                return dict(row) if row else None
            if intent == "score":
                return {
                    "runs": total_runs,
                    "wickets": total_wickets,
                    "overs": f"{legal_balls // 6}.{legal_balls % 6}",
                    "run_rate": round(total_runs / (legal_balls / 6), 2) if legal_balls else 0.0,
                    "innings": innings,
                }
            if intent == "wickets":
                return {"wickets": total_wickets, "innings": innings}
            if intent == "run_rate":
                return {
                    "run_rate": round(total_runs / (legal_balls / 6), 2) if legal_balls else 0.0,
                    "legal_balls": legal_balls,
                }
            if intent == "current_over":
                return {
                    "overs": f"{legal_balls // 6}.{legal_balls % 6}",
                    "innings": innings,
                }
            return None



def is_valid_email(email: str) -> bool:
    """A small practical email check; confirmation flows are outside this demo."""
    return bool(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email.strip()))


db = Database()
