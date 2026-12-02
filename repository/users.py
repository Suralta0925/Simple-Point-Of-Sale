from pydantic import BaseModel

from models import CreateUser
from .repository import Repository


class UserRepo(Repository):

    def create(self, user: CreateUser):
        cursor = self._cursor()

        try:
            cursor.execute("""insert into users(username, password_hash, first_name, last_name, role_id)
                      values (?, ?, ?,?,?)""",
                   (user.username, user.password,user.first_name, user.last_name, user.role))
        finally:
            cursor.close()

    def update(self, user_id,data: CreateUser):
        cursor = self._cursor()
        try:
            cursor.execute("""update users set 
                           username=?, first_name=?, last_name=?,
                           role_id=? where user_id = ?""", (data.username, data.first_name, data.last_name, data.role, user_id))
            if data.password:
                cursor.execute("""update users set password_hash = ? where user_id =?""",(data.password, user_id))
        finally:
            cursor.close()

    def delete(self, user_id):
        cursor = self._cursor()
        try:
            cursor.execute("""update users set is_active = 0 where user_id=?""",(user_id,))
        finally:
            cursor.close()

    def readAll(self):
        cursor = self._cursor()
        try:
            cursor.execute("""select u.user_id, u.username , u.password_hash as password, u.first_name, u.last_name, r.role_name as role
                              from users u inner join roles r on u.role_id=r.role_id where u.is_active = 1""")
            return self._fetchAll(cursor)
        finally:
            cursor.close()
