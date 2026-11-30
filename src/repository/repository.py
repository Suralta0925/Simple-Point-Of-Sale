from __future__ import annotations

import sqlite3
from typing import TypeVar

from pydantic import BaseModel

M = TypeVar("M", bound=BaseModel)


class Repository:
    """Base class for repositories: owns the connection and the small query helpers.

    A repository only talks SQL. Business rules (hashing, validation) live in services.
    """

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn

    def _fetch_one(self, model: type[M], sql: str, params: tuple = ()) -> M | None:
        row = self._conn.execute(sql, params).fetchone()
        return model.model_validate(dict(row)) if row else None

    def _fetch_all(self, model: type[M], sql: str, params: tuple = ()) -> list[M]:
        rows = self._conn.execute(sql, params).fetchall()
        return [model.model_validate(dict(row)) for row in rows]

    def _execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        return self._conn.execute(sql, params)
