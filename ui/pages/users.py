import sample_data as data  # DB: replace with your own module (see sample_data.py)
from ui.helpers import required
from ui.pages.record_page import RecordPage
from ui.record_form import Field

ROLES = [("Admin", "admin"), ("Cashier", "cashier")]  # roles.role_name values


class UsersPage(RecordPage):
    NOUN = "user"
    SEARCH_HINT = "Search by name or username"
    COLUMNS = (("id", "ID", 70, "w"), ("username", "Username", 180, "w"),
               ("name", "Name", 240, "w"), ("role", "Role", 120, "w"))
    FIELDS = (Field("first_name", "First name"), Field("last_name", "Last name"), Field("username", "Username"),
              Field("role", "Role", "dropdown", ROLES), Field("password", "Temporary password", "password"))
    EDIT_LABELS = {"password": "New password (blank keeps current)"}
    HIDDEN_IN_VIEW = ("password",)

    def load(self):
        # DB needs: every ACTIVE user (users.is_active = 1), ordered by user_id:
        #   user_id, username, first_name, last_name, role ('admin' / 'cashier' = roles.role_name via JOIN).
        #   Do NOT return the password hash.
        return data.get_users()

    def record_id(self, user):
        return user["user_id"]

    def table_values(self, user):
        return (user["user_id"], user["username"], f"{user['first_name']} {user['last_name']}",
                user["role"].capitalize())

    def form_values(self, user):
        return {"first_name": user["first_name"], "last_name": user["last_name"],
                "username": user["username"], "role": user["role"], "password": ""}

    def search_text(self, user):
        return f"{user['first_name']} {user['last_name']} {user['username']}"

    def record_name(self, values):
        return f"{values.get('first_name', '')} {values.get('last_name', '')}".strip() or "this user"

    def _checked(self, values):
        """The form text, checked. Raises ValueError with a readable sentence."""
        if not values["role"]:
            raise ValueError("Choose a role.")
        return (required(values["first_name"], "First name", 60), required(values["last_name"], "Last name", 60),
                required(values["username"], "Username", 50), values["role"])

    def create(self, values):
        first, last, username, role = self._checked(values)
        password = required(values["password"], "Temporary password", 100)
        # DB: INSERT a user (role_id looked up from role). Keep a duplicate username from passing:
        #     raise ValueError("That username is already taken.")
        #     The password must be stored hashed (users.password_hash), never as plain text.
        return data.add_user(first, last, username, role, password)

    def update(self, user_id, values):
        first, last, username, role = self._checked(values)
        password = values["password"]  # empty = keep the current password
        if len(password) > 100:
            raise ValueError("Password must be at most 100 characters.")
        # DB: UPDATE the user's first_name, last_name, username, role_id; only touch password_hash
        #     when `password` is not empty. Same duplicate-username ValueError as create().
        data.update_user(user_id, first, last, username, role, password)
        if user_id == self.app.user["user_id"]:  # keep the name in the sidebar up to date
            self.app.user.update(first_name=first, last_name=last, username=username, role=role)

    def remove(self, user_id):
        if user_id == self.app.user["user_id"]:
            raise ValueError("You cannot delete the account you are signed in with.")
        # DB: soft delete -> UPDATE users SET is_active = 0 WHERE user_id = ?  (old sales keep pointing at it)
        data.delete_user(user_id)
