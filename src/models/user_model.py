from pydantic import BaseModel, Field, ValidationInfo, field_validator

# (label shown, value stored in roles.role_name)
ROLE_OPTIONS = [("Admin", "admin"), ("Cashier", "cashier")]

_LABELS = {
    "username": "Username",
    "first_name": "First name",
    "last_name": "Last name",
    "temp_password": "Temporary password",
}
_MAX_LENGTH = {"username": 50, "first_name": 60, "last_name": 60, "temp_password": 100}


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


class _UserFields(BaseModel):
    """What the add and edit forms have in common. Checks the text before it reaches the database."""

    username: str
    first_name: str
    last_name: str
    role_name: str = Field(default="cashier", json_schema_extra={
        "type": "dropdown",
        "options": ROLE_OPTIONS,
    })

    @field_validator("username", "first_name", "last_name")
    @classmethod
    def _required_text(cls, value: str, info: ValidationInfo) -> str:
        value = value.strip()
        label = _LABELS[info.field_name]
        if not value:
            raise ValueError(f"{label} is required.")
        if len(value) > _MAX_LENGTH[info.field_name]:
            raise ValueError(f"{label} must be at most {_MAX_LENGTH[info.field_name]} characters.")
        return value

    @field_validator("role_name", mode="before")
    @classmethod
    def _known_role(cls, value) -> str:
        if value not in {role for _, role in ROLE_OPTIONS}:
            raise ValueError("Choose a role.")
        return value


class CreateUser(_UserFields):
    """What an admin provides to create an account."""

    temp_password: str  # plain text on purpose: the user must change it at first login

    @field_validator("temp_password")
    @classmethod
    def _password_required(cls, value: str) -> str:
        if not value:
            raise ValueError("Temporary password is required.")
        if len(value) > _MAX_LENGTH["temp_password"]:
            raise ValueError(f"Temporary password must be at most {_MAX_LENGTH['temp_password']} characters.")
        return value


class UpdateUser(_UserFields):
    """What an admin provides when editing an account. A blank password keeps the current one."""

    temp_password: str = ""

    @field_validator("temp_password")
    @classmethod
    def _password_length(cls, value: str) -> str:
        if len(value) > _MAX_LENGTH["temp_password"]:
            raise ValueError(f"Temporary password must be at most {_MAX_LENGTH['temp_password']} characters.")
        return value


class LoginUser(BaseModel):
    """What the login form provides."""

    username: str
    password: str  # exactly what was typed (not a hash)

class SalesUserRanking(BaseModel):
    first_name : str
    last_name: str
    total_sales: float

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"