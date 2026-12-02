from database import Database
from models import CreateUser
from repository import UserRepo
from service.service import Service


class UserService(Service):

    def getAllUsers(self):
        with self._db.transaction() as conn:
            return UserRepo(conn).readAll()
    def createUser(self, first_name, last_name,  username, role, password):
        user_model = CreateUser(
            first_name=first_name,
            last_name= last_name,
            username=username,
            role=role,
            password=password
        )
        with self._db.transaction() as conn:
            UserRepo(conn).create(user_model)

    def updateUser(self, user_id, first_name, last_name, username, role, password):
        user_model = CreateUser(
            first_name=first_name,
            last_name = last_name,
            role = role,
            password=password,
            username=username
        )
        with self._db.transaction() as conn:
            UserRepo(conn).update(user_id, user_model)

    def deleteUser(self, user_id):
        with self._db.transaction() as conn:
            UserRepo(conn).delete(user_id)