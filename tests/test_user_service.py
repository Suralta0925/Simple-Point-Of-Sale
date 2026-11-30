"""Run from the project root:  python -m unittest discover -s tests -v"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from database import Database  # noqa: E402
from models import CreateUser, LoginUser  # noqa: E402
from repository import UserRepo  # noqa: E402
from service import UserService  # noqa: E402

ADMIN = LoginUser(username="Cr4zyC0d3rz", password="Suralta123")  # seeded by posDB.sql


class UserServiceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self._tmp.name) / "test.db")  # built from posDB.sql
        self.service = UserService(self.db)

    def tearDown(self):
        self._tmp.cleanup()

    def test_fresh_database_is_created_from_schema(self):
        with self.db.transaction() as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertTrue({"users", "roles", "products", "sales", "sale_items", "payments"} <= tables)

    def test_seeded_admin_can_log_in(self):
        result = self.service.login(ADMIN)
        self.assertTrue(result.success)
        self.assertEqual(result.data.role_name, "admin")
        self.assertTrue(result.data.must_change_password)

    def test_wrong_password_and_unknown_user_are_rejected_the_same_way(self):
        bad_pw = self.service.login(LoginUser(username=ADMIN.username, password="nope"))
        no_user = self.service.login(LoginUser(username="ghost", password="nope"))
        self.assertFalse(bad_pw.success)
        self.assertFalse(no_user.success)
        self.assertEqual(bad_pw.message, no_user.message)

    def test_changing_own_password_hashes_it(self):
        user_id = self.service.login(ADMIN).data.user_id
        self.assertTrue(self.service.change_own_password(user_id, "NewSecret!1").success)

        self.assertFalse(self.service.login(ADMIN).success)  # old password no longer works
        result = self.service.login(LoginUser(username=ADMIN.username, password="NewSecret!1"))
        self.assertTrue(result.success)
        self.assertFalse(result.data.must_change_password)
        self.assertTrue(result.data.password_hash.startswith("$2"))  # bcrypt, not plain text

    def test_admin_reset_forces_a_change_again(self):
        user_id = self.service.login(ADMIN).data.user_id
        self.service.change_own_password(user_id, "NewSecret!1")
        self.assertTrue(self.service.reset_password(user_id, "temp123").success)

        result = self.service.login(LoginUser(username=ADMIN.username, password="temp123"))
        self.assertTrue(result.success)
        self.assertTrue(result.data.must_change_password)

    def test_create_account_and_duplicate_username(self):
        new = CreateUser(username="maria", temp_password="pw1", first_name="Maria", last_name="Santos")
        self.assertTrue(self.service.create_account(new).success)
        self.assertFalse(self.service.create_account(new).success)  # username is UNIQUE

        users = self.service.list_users().data
        self.assertEqual([u.username for u in users], ["Cr4zyC0d3rz", "maria"])
        self.assertEqual(users[1].role_name, "cashier")
        self.assertEqual(users[1].full_name, "Maria Santos")

    def test_deactivated_user_cannot_log_in_or_be_listed(self):
        with self.db.transaction() as conn:
            UserRepo(conn).deactivate(1)
        self.assertFalse(self.service.login(ADMIN).success)
        self.assertEqual(self.service.list_users().data, [])

    def test_overlong_password_is_rejected_cleanly(self):
        result = self.service.change_own_password(1, "x" * 100)
        self.assertFalse(result.success)

    def test_failed_schema_does_not_leave_a_broken_db_file(self):
        bad_schema = Path(self._tmp.name) / "bad.sql"
        bad_schema.write_text("CREATE TABLE oops (")
        target = Path(self._tmp.name) / "broken.db"
        with self.assertRaises(Exception):
            Database(target, bad_schema)
        self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
