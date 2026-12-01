from __future__ import annotations

from models import CreateUser, UpdateUser, UserModel, SalesUserRanking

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
        return self._fetch_one(UserModel, self._SELECT + " AND u.user_id = %s", (user_id,))

    def get_by_username(self, username: str) -> UserModel | None:
        return self._fetch_one(UserModel, self._SELECT + " AND u.username = %s", (username,))

    def get_all(self) -> list[UserModel]:
        return self._fetch_all(UserModel, self._SELECT + " ORDER BY u.user_id")

    def create(self, user: CreateUser) -> int:
        result = self._execute(
            """
            INSERT INTO users (role_id, username, password_hash, first_name, last_name)
            VALUES ((SELECT role_id FROM roles WHERE role_name = %s), %s, %s, %s, %s);""",
            (user.role_name, user.username, user.temp_password, user.first_name, user.last_name),
        )
        return result.lastrowid

    def getSaleRanking(self)  -> list[SalesUserRanking]:
        return self._fetch_all(SalesUserRanking,
        """
        select u.first_name, u.last_name, coalesce(s.total_amount, 0)
        as total_sales from users u  left join sales s on u.user_id = s.user_id
        where u.role_id=2 group by u.user_id order by total_sales desc;
        """)

    def update(self, user_id: int, user: UpdateUser) -> bool:
        """Change name, username and role. The password has its own method (set_password)."""
        result = self._execute(
            """
            UPDATE users
            SET role_id = (SELECT role_id FROM roles WHERE role_name = %s),
                username = %s, first_name = %s, last_name = %s
            WHERE user_id = %s AND is_active = 1
            """,
            (user.role_name, user.username, user.first_name, user.last_name, user_id),
        )
        return result.rowcount > 0

    def set_password(self, user_id: int, password_hash: str, must_change: bool) -> bool:
        result = self._execute(
            "UPDATE users SET password_hash = %s, must_change_password = %s WHERE user_id = %s",
            (password_hash, int(must_change), user_id),
        )
        return result.rowcount > 0

    def deactivate(self, user_id: int) -> bool:
        """Soft delete: the row stays (sales history keeps pointing at it)."""
        result = self._execute("UPDATE users SET is_active = 0 WHERE user_id = %s AND is_active = 1", (user_id,))
        return result.rowcount > 0
