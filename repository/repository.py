from abc import ABC, abstractmethod

from mariadb import Connection
from pydantic import BaseModel


class Repository(ABC):

    def __init__(self, conn: Connection):
        self._conn = conn
    def _cursor(self):
        return self._conn.cursor()

    def _fetchAll(self, cursor):
        cols = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
        return [dict(zip(cols, row)) for row in rows]


    @abstractmethod
    def create(self, data: BaseModel): pass
    @abstractmethod
    def readAll(self): pass
    @abstractmethod
    def update(self, table_data,data: BaseModel): pass
    @abstractmethod
    def delete(self, table_id): pass