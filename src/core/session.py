from __future__ import annotations

from models import UserModel


class Session:
    """Remembers who is logged in."""

    def __init__(self):
        self.user: UserModel | None = None

    @property
    def is_logged_in(self) -> bool:
        return self.user is not None

    def login(self, user: UserModel) -> None:
        self.user = user

    def logout(self) -> None:
        self.user = None
