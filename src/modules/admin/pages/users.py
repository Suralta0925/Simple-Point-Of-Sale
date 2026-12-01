from __future__ import annotations

from pydantic import ValidationError

from models import ROLE_OPTIONS, CreateUser, UpdateUser, first_error
from service import ServiceResponse
from ui import Field

from .record_page import RecordPage


class UsersPage(RecordPage):
    NOUN = "user"
    SEARCH_HINT = "Search by name or username"
    COLUMNS = (
        ("id", "ID", 70, "w"),
        ("username", "Username", 170, "w"),
        ("name", "Name", 220, "w"),
        ("role", "Role", 110, "w"),
        ("password", "Password", 110, "w"),
    )
    FIELDS = (
        Field("first_name", "First name"),
        Field("last_name", "Last name"),
        Field("username", "Username"),
        Field("role_name", "Role", type="dropdown", options=ROLE_OPTIONS),
        Field("temp_password", "Temporary password", type="password"),
    )
    EDIT_LABELS = {"temp_password": "New temporary password (blank keeps current)"}
    HIDDEN_IN_VIEW = ("temp_password",)

    def load_records(self) -> ServiceResponse:
        return self.app.user_service.list_users()

    def record_id(self, user) -> int:
        return user.user_id

    def table_values(self, user):
        # never print a password; just say whether the user still has to choose their own
        return (user.user_id, user.username, user.full_name, user.role_name.capitalize(),
                "Temporary" if user.must_change_password else "Set")

    def form_values(self, user) -> dict:
        return {"first_name": user.first_name, "last_name": user.last_name, "username": user.username,
                "role_name": user.role_name, "temp_password": ""}

    def search_text(self, user) -> str:
        return f"{user.full_name} {user.username}"

    def record_name(self, values: dict) -> str:
        return f"{values.get('first_name', '')} {values.get('last_name', '')}".strip() or "this user"

    def create(self, values: dict) -> ServiceResponse:
        try:
            data = CreateUser(**values)
        except ValidationError as exc:
            return ServiceResponse.fail(first_error(exc))
        return self.app.user_service.create_account(data)

    def update(self, record_id: int, values: dict) -> ServiceResponse:
        try:
            data = UpdateUser(**values)
        except ValidationError as exc:
            return ServiceResponse.fail(first_error(exc))
        return self.app.user_service.update_user(record_id, data)

    def remove(self, record_id: int) -> ServiceResponse:
        return self.app.user_service.delete_user(record_id, self.app.session.user.user_id)
