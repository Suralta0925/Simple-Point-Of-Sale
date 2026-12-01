"""Run from the project root:  python -m unittest discover -s tests -v

Needs a running MariaDB. Each test gets its own throw-away database (quickmart_test_<random>) that is
dropped afterwards, so your real data is never touched. Connection details come from the same
QUICKMART_DB_* environment variables / config/db_config.py as the app; the user needs the CREATE and
DROP privilege (e.g.  GRANT ALL ON `quickmart%`.* TO 'quickmart'@'localhost';).
The tests are skipped when the server cannot be reached.
"""
import dataclasses
import sys
import unittest
import uuid
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mysql.connector import connect  # noqa: E402

from config import DB_CONFIG  # noqa: E402
from database import Database, DatabaseError  # noqa: E402
from models import CreateUser, LoginUser, SaveProduct, UpdateUser  # noqa: E402
from repository import UserRepo  # noqa: E402
from service import ProductService, UserService  # noqa: E402

ADMIN = LoginUser(username="Cr4zyC0d3rz", password="Suralta123")  # seeded by posDB.sql


def _admin_connection(config):
    return connect(host=config.host, port=config.port, user=config.user, password=config.password)


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        self.config = dataclasses.replace(DB_CONFIG, database=f"quickmart_test_{uuid.uuid4().hex[:8]}")
        try:
            _admin_connection(self.config).close()
        except DatabaseError as exc:
            self.skipTest(f"MariaDB not reachable: {exc}")
        self.addCleanup(self._drop_database)

    def _drop_database(self):
        with closing(_admin_connection(self.config)) as conn, closing(conn.cursor()) as cur:
            cur.execute(f"DROP DATABASE IF EXISTS `{self.config.database}`")


class DatabaseTests(DatabaseTestCase):
    def test_fresh_database_is_created_from_schema(self):
        db = Database(self.config)  # database does not exist yet: it is created for us
        with db.transaction() as conn, closing(conn.cursor()) as cur:
            cur.execute("SHOW TABLES")
            tables = {r[0].lower() for r in cur.fetchall()}
        self.assertTrue({"users", "roles", "products", "categories", "sales", "sale_items", "payments"} <= tables)

    def test_pool_defaults_to_five_and_is_configurable(self):
        self.assertEqual(DB_CONFIG.pool_size, 5)
        self.assertEqual(Database(self.config).pool_size, 5)
        with self.assertRaises(ValueError):
            dataclasses.replace(self.config, pool_size=0)
        with self.assertRaises(ValueError):
            dataclasses.replace(self.config, database="bad name; DROP")

    def test_connections_are_returned_to_the_pool(self):
        db = Database(self.config)
        for _ in range(db.pool_size * 3):  # more borrows than the pool holds: only works if they are returned
            with db.transaction() as conn, closing(conn.cursor()) as cur:
                cur.execute("SELECT 1")
                cur.fetchall()

    def test_transaction_commits_on_success_and_rolls_back_on_error(self):
        db = Database(self.config)
        with self.assertRaises(RuntimeError):
            with db.transaction() as conn:
                UserRepo(conn).set_password(1, "changed", False)
                raise RuntimeError("boom")
        self.assertTrue(UserService(db).login(ADMIN).success)  # rolled back: old password still works

        with db.transaction() as conn:
            UserRepo(conn).set_password(1, "changed", True)
        self.assertTrue(UserService(db).login(LoginUser(username=ADMIN.username, password="changed")).success)

    def test_failed_schema_leaves_no_half_built_database(self):
        bad_schema = Path(__file__).parent / "_bad_schema.sql"
        bad_schema.write_text("CREATE TABLE users (id INT);\nCREATE TABLE oops (")
        self.addCleanup(bad_schema.unlink)
        with self.assertRaises(DatabaseError):
            Database(self.config, bad_schema)
        # the half-made `users` table must be gone, otherwise the next start would skip the real schema
        db = Database(self.config)
        self.assertTrue(UserService(db).login(ADMIN).success)


class UserServiceTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.db = Database(self.config)
        self.service = UserService(self.db)

    def _new(self, username="maria"):
        return self.service.create_account(
            CreateUser(username=username, temp_password="pw1", first_name="Maria", last_name="Santos"))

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
        self.assertFalse(self.service.login(ADMIN).success)
        result = self.service.login(LoginUser(username=ADMIN.username, password="NewSecret!1"))
        self.assertTrue(result.success)
        self.assertFalse(result.data.must_change_password)
        self.assertTrue(result.data.password_hash.startswith("$2"))

    def test_admin_reset_forces_a_change_again(self):
        user_id = self.service.login(ADMIN).data.user_id
        self.service.change_own_password(user_id, "NewSecret!1")
        self.assertTrue(self.service.reset_password(user_id, "temp123").success)
        result = self.service.login(LoginUser(username=ADMIN.username, password="temp123"))
        self.assertTrue(result.success)
        self.assertTrue(result.data.must_change_password)

    def test_create_account_and_duplicate_username(self):
        self.assertTrue(self._new().success)
        self.assertFalse(self._new().success)  # username is UNIQUE
        users = self.service.list_users().data
        self.assertEqual([u.username for u in users], ["Cr4zyC0d3rz", "maria"])
        self.assertEqual(users[1].role_name, "cashier")
        self.assertEqual(users[1].full_name, "Maria Santos")

    def test_update_user_changes_fields_and_optionally_the_password(self):
        user_id = self._new().data
        same = UpdateUser(username="maria", first_name="Maria", last_name="Santos", role_name="cashier")
        self.assertTrue(self.service.update_user(user_id, same).success)  # nothing changed is not "not found"

        edit = UpdateUser(username="maria2", first_name="Mary", last_name="Cruz", role_name="admin")
        self.assertTrue(self.service.update_user(user_id, edit).success)
        user = next(u for u in self.service.list_users().data if u.user_id == user_id)
        self.assertEqual((user.username, user.full_name, user.role_name), ("maria2", "Mary Cruz", "admin"))
        self.assertEqual(user.password_hash, "pw1")  # blank password keeps the old one

        reset = edit.model_copy(update={"temp_password": "newtemp"})
        self.assertTrue(self.service.update_user(user_id, reset).success)
        self.assertTrue(self.service.login(LoginUser(username="maria2", password="newtemp")).success)

    def test_update_to_taken_username_fails_and_changes_nothing(self):
        user_id = self._new().data
        clash = UpdateUser(username=ADMIN.username, first_name="X", last_name="Y", role_name="cashier",
                           temp_password="shouldnotstick")
        self.assertFalse(self.service.update_user(user_id, clash).success)
        user = next(u for u in self.service.list_users().data if u.user_id == user_id)
        self.assertEqual(user.password_hash, "pw1")

    def test_delete_user_and_cannot_delete_yourself(self):
        user_id = self._new().data
        admin_id = self.service.login(ADMIN).data.user_id
        self.assertFalse(self.service.delete_user(admin_id, acting_user_id=admin_id).success)
        self.assertTrue(self.service.delete_user(user_id, acting_user_id=admin_id).success)
        self.assertFalse(self.service.delete_user(user_id, acting_user_id=admin_id).success)  # already gone
        self.assertEqual([u.username for u in self.service.list_users().data], ["Cr4zyC0d3rz"])

    def test_deactivated_user_cannot_log_in_or_be_listed(self):
        with self.db.transaction() as conn:
            UserRepo(conn).deactivate(1)
        self.assertFalse(self.service.login(ADMIN).success)
        self.assertEqual(self.service.list_users().data, [])

    def test_overlong_password_is_rejected_cleanly(self):
        self.assertFalse(self.service.change_own_password(1, "x" * 100).success)

    def test_form_input_is_validated(self):
        from pydantic import ValidationError
        from models import first_error
        with self.assertRaises(ValidationError) as ctx:
            CreateUser(username="  ", temp_password="x", first_name="A", last_name="B")
        self.assertEqual(first_error(ctx.exception), "Username is required.")
        with self.assertRaises(ValidationError) as ctx:
            CreateUser(username="a", temp_password="x", first_name="A", last_name="B", role_name=None)
        self.assertEqual(first_error(ctx.exception), "Choose a role.")


class ProductServiceTests(DatabaseTestCase):
    def setUp(self):
        super().setUp()
        self.service = ProductService(Database(self.config))
        self.category = self.service.list_categories().data[0]

    def _product(self, **kw):
        base = dict(product_name="Milk 1L", category_id=self.category.category_id,
                    selling_price="85.50", stock_quantity="12")
        return SaveProduct(**{**base, **kw})

    def test_categories_are_seeded(self):
        self.assertGreaterEqual(len(self.service.list_categories().data), 5)

    def test_create_update_delete(self):
        created = self.service.create_product(self._product())
        self.assertTrue(created.success)
        product = self.service.list_products().data[0]
        self.assertEqual((product.product_name, str(product.selling_price), product.stock_quantity),
                         ("Milk 1L", "85.50", 12))

        other = self.service.list_categories().data[-1]
        self.assertTrue(self.service.update_product(
            created.data, self._product(product_name="Milk 2L", category_id=other.category_id,
                                        selling_price="1,150", stock_quantity="3")).success)
        product = self.service.list_products().data[0]
        self.assertEqual((product.product_name, product.category_name, str(product.selling_price)),
                         ("Milk 2L", other.category_name, "1150.00"))

        self.assertTrue(self.service.delete_product(created.data).success)
        self.assertEqual(self.service.list_products().data, [])
        self.assertFalse(self.service.delete_product(created.data).success)

    def test_unknown_category_and_missing_product(self):
        self.assertFalse(self.service.create_product(self._product(category_id=99999)).success)
        self.assertFalse(self.service.update_product(12345, self._product()).success)

    def test_form_input_is_validated(self):
        from pydantic import ValidationError
        from models import first_error
        cases = [
            (dict(product_name=" "), "Product name is required."),
            (dict(selling_price="abc"), "Price must be a number, for example 25.50."),
            (dict(selling_price="-1"), "Price cannot be negative."),
            (dict(selling_price="1.234"), "Price can have at most 2 decimal places."),
            (dict(stock_quantity="1.5"), "Stock must be a whole number, for example 24."),
            (dict(stock_quantity="-3"), "Stock cannot be negative."),
            (dict(category_id=None), "Choose a category."),
        ]
        for change, message in cases:
            with self.subTest(change=change), self.assertRaises(ValidationError) as ctx:
                self._product(**change)
            self.assertEqual(first_error(ctx.exception), message)


if __name__ == "__main__":
    unittest.main()
