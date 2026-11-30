from __future__ import annotations

from models import CreateUser, UserModel

from .repository import Repository


class UserRepo(Repository):
    _SELECT = """
        SELECT u.user_id, u.username, u.password_hash, r.role_name,
               u.first_name, u.last_name, u.must_change_password
        FROM users u
        JOIN roles r ON r.role_id = u.role_id
        WHERE u.is_active = 1
    """

    def get_by_id(self, user_id: int) -> UserModel | None:
        return self._fetch_one(UserModel, self._SELECT + " AND u.user_id = ?", (user_id,))

    def get_by_username(self, username: str) -> UserModel | None:
        return self._fetch_one(UserModel, self._SELECT + " AND u.username = ?", (username,))

    def get_all(self) -> list[UserModel]:
        return self._fetch_all(UserModel, self._SELECT + " ORDER BY u.user_id")

    def create(self, user: CreateUser) -> int:
        cursor = self._execute(
            """
            INSERT INTO users (role_id, username, password_hash, first_name, last_name)
            VALUES ((SELECT role_id FROM roles WHERE role_name = ?), ?, ?, ?, ?)
            """,
            (user.role_name, user.username, user.temp_password, user.first_name, user.last_name),
        )
        return cursor.lastrowid

    def set_password(self, user_id: int, password_hash: str, must_change: bool) -> bool:
        cursor = self._execute(
            "UPDATE users SET password_hash = ?, must_change_password = ? WHERE user_id = ?",
            (password_hash, int(must_change), user_id),
        )
        return cursor.rowcount > 0

    def deactivate(self, user_id: int) -> bool:
        """Soft delete: the row stays (sales history keeps pointing at it)."""
        cursor = self._execute("UPDATE users SET is_active = 0 WHERE user_id = ?", (user_id,))
        return cursor.rowcount > 0
