"""User business rules: login, listing, account creation, password handling.

Password lifecycle
------------------
1. An admin creates/resets an account with a TEMPORARY password. It is stored as plain
   text (so the admin can read it out) and `must_change_password` is 1.
2. When the user chooses their own password it is bcrypt-hashed and
   `must_change_password` becomes 0.
"""
from __future__ import annotations

import secrets
import sqlite3

import bcrypt

from database import Database
from models import CreateUser, LoginUser, UserModel
from repository import UserRepo

from .service_response import ServiceResponse

BCRYPT_MAX_BYTES = 72  # bcrypt cannot hash anything longer than this


class UserService:
    def __init__(self, db: Database):
        self._db = db

    # ------------------------------------------------------------------ queries
    def login(self, credentials: LoginUser) -> ServiceResponse:
        """On success, `data` holds the UserModel. The caller decides what to do with it."""
        try:
            with self._db.transaction() as conn:
                user = UserRepo(conn).get_by_username(credentials.username)
        except sqlite3.Error as exc:
            return ServiceResponse.fail("Could not reach the database.", error=exc)

        if user is None or not self._password_matches(user, credentials.password):
            return ServiceResponse.fail("Invalid credentials.")
        return ServiceResponse.ok("Logged in.", data=user)

    def list_users(self) -> ServiceResponse:
        """On success, `data` is a list[UserModel]."""
        try:
            with self._db.transaction() as conn:
                users = UserRepo(conn).get_all()
        except sqlite3.Error as exc:
            return ServiceResponse.fail("Could not load users.", error=exc)
        return ServiceResponse.ok(data=users)

    # ----------------------------------------------------------------- commands
    def create_account(self, user: CreateUser) -> ServiceResponse:
        try:
            with self._db.transaction() as conn:
                UserRepo(conn).create(user)
        except sqlite3.IntegrityError as exc:
            return ServiceResponse.fail("That username is taken (or the role is invalid).", error=exc)
        except sqlite3.Error as exc:
            return ServiceResponse.fail("Unable to create user.", error=exc)
        return ServiceResponse.ok("Successfully created user.")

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
        except sqlite3.Error as exc:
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
