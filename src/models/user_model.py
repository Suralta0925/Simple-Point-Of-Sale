

from pydantic import BaseModel, Field


class UserModel(BaseModel):
    """A user as stored in the database (joined with its role name)."""

    user_id: int
    username: str
    password_hash: str
    role_name: str
    first_name: str
    last_name: str
    must_change_password: bool

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class CreateUser(BaseModel):
    """What an admin provides to create an account."""

    username: str
    temp_password: str  # plain text on purpose: the user must change it at first login
    first_name: str
    last_name: str
    role_name: str = Field(json_schema_extra={
        "type": "dropdown",
        "options": [("Admin", "admin"), ("Cashier", "cashier")],
    })


class LoginUser(BaseModel):
    """What the login form provides."""

    username: str
    password: str  # exactly what was typed (not a hash)
