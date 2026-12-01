"""MariaDB access. App creates ONE Database (it owns the connection pool) and hands it to whoever needs it.

    db = Database()                      # settings come from config/db_config.py
    with db.transaction() as conn:       # a pooled connection: commit on success, rollback on error
        UserRepo(conn).get_all()
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from pathlib import Path
from typing import Iterator

from mysql.connector import Error as DatabaseError          # noqa: F401  (re-exported for services)
from mysql.connector import IntegrityError                  # noqa: F401  (re-exported for services)
from mysql.connector import connect, errorcode
from mysql.connector.constants import ClientFlag
from mysql.connector.pooling import MySQLConnectionPool, PooledMySQLConnection

from config import DB_CONFIG, DatabaseConfig

Connection = PooledMySQLConnection

_HERE = Path(__file__).resolve().parent
SCHEMA_PATH = _HERE / "posDB.sql"


def split_statements(script: str) -> list[str]:
    """Split a .sql file into single statements (the driver runs one statement per call).

    Understands '...' "..." `...` quoting and `-- comment` lines, so a ';' inside a string is safe.
    """
    statements: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    i, n = 0, len(script)
    while i < n:
        ch = script[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:  # escaped character inside a string
                i += 1
                buf.append(script[i])
            elif ch == quote:
                quote = None
        elif ch in ("'", '"', "`"):
            quote = ch
            buf.append(ch)
        elif script.startswith("--", i):  # comment: skip to the end of the line
            newline = script.find("\n", i)
            i = n if newline == -1 else newline
            continue
        elif ch == ";":
            statement = "".join(buf).strip()
            if statement:
                statements.append(statement)
            buf = []
        else:
            buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


class Database:
    def __init__(self, config: DatabaseConfig = DB_CONFIG, schema_path: Path = SCHEMA_PATH):
        self._config = config
        self._ensure_database()
        self._pool = MySQLConnectionPool(
            pool_name=config.pool_name,
            pool_size=config.pool_size,
            pool_reset_session=True,  # each borrower starts from a clean session
            **self._connect_args(),
        )
        if "users" not in self._table_names():
            self._create_from_schema(Path(schema_path))

    @property
    def pool_size(self) -> int:
        return self._config.pool_size

    # ------------------------------------------------------------------ setup
    def _connect_args(self, with_database: bool = True) -> dict:
        cfg = self._config
        args = {
            "host": cfg.host,
            "port": cfg.port,
            "user": cfg.user,
            "password": cfg.password,
            "charset": "utf8mb4",
            "connection_timeout": cfg.connect_timeout,
            # UPDATE reports rows *matched*, not rows *changed* (what sqlite did), so saving a
            # record without changing anything is not mistaken for "record not found".
            "client_flags": [ClientFlag.FOUND_ROWS],
            "autocommit": False,
        }
        if with_database:
            args["database"] = cfg.database
        return args

    def _ensure_database(self) -> None:
        """Make sure the database exists; create it on first run."""
        try:
            connect(**self._connect_args()).close()
            return
        except DatabaseError as exc:
            if exc.errno != errorcode.ER_BAD_DB_ERROR:  # anything but "unknown database" is a real error
                raise
        with closing(connect(**self._connect_args(with_database=False))) as conn, closing(conn.cursor()) as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{self._config.database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )

    def _table_names(self) -> set[str]:
        with self.transaction() as conn, closing(conn.cursor()) as cur:
            cur.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE()"
            )
            return {str(row[0]).lower() for row in cur.fetchall()}

    def _create_from_schema(self, schema_path: Path) -> None:
        statements = split_statements(schema_path.read_text(encoding="utf8"))
        existing = self._table_names()
        try:
            with self.transaction() as conn, closing(conn.cursor()) as cur:
                for statement in statements:
                    cur.execute(statement)
        except Exception:
            # CREATE TABLE cannot be rolled back, so undo it by hand. Otherwise the next start would
            # see a `users` table, think the database is ready, and the seed rows would be missing.
            self._drop_tables(self._table_names() - existing)
            raise

    def _drop_tables(self, names: set[str]) -> None:
        with self.transaction() as conn, closing(conn.cursor()) as cur:
            cur.execute("SET FOREIGN_KEY_CHECKS = 0")
            for name in names:
                cur.execute(f"DROP TABLE IF EXISTS `{name}`")
            cur.execute("SET FOREIGN_KEY_CHECKS = 1")

    # ----------------------------------------------------------- transactions
    @contextmanager
    def transaction(self) -> Iterator[Connection]:
        """Borrow a connection from the pool; commit if the block succeeds, roll back if it raises.
        The connection always goes back to the pool afterwards.

            with db.transaction() as conn:
                UserRepo(conn).get_all()
        """
        conn = self._pool.get_connection()
        try:
            yield conn
            conn.commit()
        except BaseException:
            try:
                conn.rollback()
            except DatabaseError:
                pass  # the connection itself is broken; the original error is the useful one
            raise
        finally:
            conn.close()  # for a pooled connection this means "give it back", not "disconnect"
