"""User business rules: login, listing, account create/edit/delete, password handling.

Password lifecycle
------------------
1. An admin creates/resets an account with a TEMPORARY password. It is stored as plain
   text (so the admin can read it out) and `must_change_password` is 1.
2. When the user chooses their own password it is bcrypt-hashed and
   `must_change_password` becomes 0.
"""
from __future__ import annotations

import secrets

import bcrypt

from database import Database, DatabaseError, IntegrityError
from models import CreateUser, LoginUser, UpdateUser, UserModel
from repository import UserRepo

from .service_response import ServiceResponse

BCRYPT_MAX_BYTES = 72  # bcrypt cannot hash anything longer than this


class UserService:
    def __init__(self, db: Database):
        self._db = db


    def CashierRanking(self):
        try:
            with self._db.transaction() as conn:
                cashiers = UserRepo(conn).getSaleRanking()
        except DatabaseError as exc:
            return ServiceResponse.fail("Could not reach the database.", error=exc)
        return ServiceResponse.ok(data=cashiers)


    # ------------------------------------------------------------------ queries
    def login(self, credentials: LoginUser) -> ServiceResponse:
        """On success, `data` holds the UserModel. The caller decides what to do with it."""
        try:
            with self._db.transaction() as conn:
                user = UserRepo(conn).get_by_username(credentials.username)
        except DatabaseError as exc:
            return ServiceResponse.fail("Could not reach the database.", error=exc)

        if user is None or not self._password_matches(user, credentials.password):
            return ServiceResponse.fail("Invalid credentials.")
        return ServiceResponse.ok("Logged in.", data=user)

    def list_users(self) -> ServiceResponse:
        """On success, `data` is a list[UserModel]."""
        try:
            with self._db.transaction() as conn:
                users = UserRepo(conn).get_all()
        except DatabaseError as exc:
            return ServiceResponse.fail("Could not load users.", error=exc)
        return ServiceResponse.ok(data=users)

    # ----------------------------------------------------------------- commands
    def create_account(self, user: CreateUser) -> ServiceResponse:
        """On success, `data` is the new user's id."""
        try:
            with self._db.transaction() as conn:
                user_id = UserRepo(conn).create(user)
        except IntegrityError as exc:
            return ServiceResponse.fail("That username is taken (or the role is invalid).", error=exc)
        except DatabaseError as exc:
            return ServiceResponse.fail("Unable to create user.", error=exc)
        return ServiceResponse.ok("Successfully created user.", data=user_id)

    def update_user(self, user_id: int, changes: UpdateUser) -> ServiceResponse:
        """Edit name, username and role. A non-blank `temp_password` also resets the password
        (the user must change it at next login). Both steps happen in ONE transaction."""
        try:
            with self._db.transaction() as conn:
                repo = UserRepo(conn)
                if not repo.update(user_id, changes):
                    return ServiceResponse.fail("User not found.")
                if changes.temp_password:
                    repo.set_password(user_id, changes.temp_password, must_change=True)
        except IntegrityError as exc:
            return ServiceResponse.fail("That username is taken (or the role is invalid).", error=exc)
        except DatabaseError as exc:
            return ServiceResponse.fail("Unable to update user.", error=exc)
        return ServiceResponse.ok("Successfully updated user.")

    def delete_user(self, user_id: int, acting_user_id: int) -> ServiceResponse:
        """Soft delete (the user can no longer sign in; past sales keep their name)."""
        if user_id == acting_user_id:
            return ServiceResponse.fail("You cannot delete the account you are signed in with.")
        try:
            with self._db.transaction() as conn:
                deleted = UserRepo(conn).deactivate(user_id)
        except DatabaseError as exc:
            return ServiceResponse.fail("Unable to delete user.", error=exc)
        if not deleted:
            return ServiceResponse.fail("User not found.")
        return ServiceResponse.ok("Successfully deleted user.")

    def change_own_password(self, user_id: int, new_password: str) -> ServiceResponse:
        """The user picks their own password -> stored hashed."""
        if not new_password:
            return ServiceResponse.fail("Password cannot be empty.")
        if len(new_password.encode("utf-8")) > BCRYPT_MAX_BYTES:
            return ServiceResponse.fail(f"Password is too long (max {BCRYPT_MAX_BYTES} bytes).")
        hashed = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        return self._store_password(user_id, hashed, must_change=False)

    def reset_password(self, user_id: int, temp_password: str) -> ServiceResponse:
        """An admin hands out a temporary password -> stored as given, user must change it."""
        if not temp_password:
            return ServiceResponse.fail("Temporary password cannot be empty.")
        return self._store_password(user_id, temp_password, must_change=True)

    # ---------------------------------------------------------------- internals
    def _store_password(self, user_id: int, value: str, must_change: bool) -> ServiceResponse:
        try:
            with self._db.transaction() as conn:
                updated = UserRepo(conn).set_password(user_id, value, must_change)
        except DatabaseError as exc:
            return ServiceResponse.fail("Unable to update the password.", error=exc)
        if not updated:
            return ServiceResponse.fail("User not found.")
        return ServiceResponse.ok("Successfully updated password!")

    @staticmethod
    def _password_matches(user: UserModel, typed: str) -> bool:
        if user.must_change_password:
            # temporary plain-text password set by an admin
            return secrets.compare_digest(typed.encode("utf-8"), user.password_hash.encode("utf-8"))
        try:
            return bcrypt.checkpw(typed.encode("utf-8"), user.password_hash.encode("utf-8"))
        except ValueError:  # stored value isn't a valid bcrypt hash
            return False
