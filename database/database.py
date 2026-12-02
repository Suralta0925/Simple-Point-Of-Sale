import mariadb
from contextlib import contextmanager

from pydantic import BaseModel


class Database:
    _instance : Database = None
    def __new__(cls , *args, **kwargs) -> 'Database':
        if cls._instance is None:
            cls._instance : Database =  super().__new__(cls)
        return cls._instance

    def __init__(self):
        if hasattr(self, '_initialized'): return
        self._pool = mariadb.ConnectionPool(
            host="localhost",
            port=3306,
            pool_size= 5,
            pool_name='quickmart',
            user='quickmart',
            password='sana_pumasar_yana_na_first_sem',
            database='quickmart'
        )
        self._initialized = True

    @contextmanager
    def transaction(self):
        conn = self._pool.get_connection()
        try:
            conn.begin()
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()


