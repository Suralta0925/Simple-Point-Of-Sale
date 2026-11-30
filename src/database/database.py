"""SQLite access. App creates ONE Database and hands it to whoever needs it."""
from __future__ import annotations

import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Iterator

_HERE = Path(__file__).resolve().parent
DEFAULT_DB_PATH = _HERE / "posDB.db"
SCHEMA_PATH = _HERE / "posDB.sql"


class Database:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH, schema_path: Path = SCHEMA_PATH):
        self._db_path = Path(db_path)
        if not self._db_path.exists():
            self._create_from_schema(Path(schema_path))

    def _create_from_schema(self, schema_path: Path) -> None:
        try:
            with closing(sqlite3.connect(self._db_path)) as conn:
                conn.executescript(schema_path.read_text(encoding="utf8"))
                conn.commit()
        except Exception:
            # Don't leave a half-built file behind: next start would think the DB exists.
            self._db_path.unlink(missing_ok=True)
            raise

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Open a connection; commit if the block succeeds, roll back if it raises.

            with db.transaction() as conn:
                UserRepo(conn).get_all()
        """
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()
