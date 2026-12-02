from database import Database


class Service:

    def __init__(self, db: Database):
        self._db = db