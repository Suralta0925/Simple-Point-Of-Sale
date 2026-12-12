"""The functions the screens call (the UI never talks to the service layer directly).

EVERY function asks your service layer again when it is called, and nothing is stored at module level,
so the screens always get fresh data from the database.

The UI imports this file with:   import sample_data as data
(When you are ready you can rename this file, e.g. to data.py, and change that one import line in the
 login, cashier and five page files.)

Conventions
  * Rows are plain dicts. The keys are the column names the UI reads.
  * Money is Decimal, dates are datetime.
  * When something cannot be done, raise ValueError("a sentence the user can read"). The screens show it in
    the message area. _call() below turns any other error (lost connection, SQL error...) into a ValueError
    too, so a database problem shows a message instead of crashing the screen.
"""
from decimal import Decimal

from database import Database
from service import UserService
from service.product_service import ProductService
from service.sale_service import SaleService

db = Database()
user_serv = UserService(db)
product_serv = ProductService(db)
sale_serv = SaleService(db)

ROLE_IDS = {"admin": 1, "cashier": 2}  # roles.role_id for each role name the UI uses


def _call(function, *args):
    """Run one service call. Anything that is not already a readable ValueError becomes one."""
    try:
        return function(*args)
    except ValueError:
        raise
    except Exception as error:  # database / connection problems
        raise ValueError(f"Database error: {error}") from error


# ---------------------------------------------------------------------------------------------- users
def _all_users():
    # fresh from the database on every call
    return _call(user_serv.getAllUsers)


def _without_password(user):
    return {key: value for key, value in user.items() if key != "password"}


def login(username, password):
    """-> the user as a dict {user_id, username, first_name, last_name, role}, or None if wrong.
    NOTE: this compares the password the way your getAllUsers() rows allow (a 'password' key). When you hash
    passwords, replace the loop with your own check, e.g. a user_serv.login(username, password)."""
    for user in _all_users():
        if user["username"] == username and user.get("password") == password:
            return _without_password(user)
    return None


def get_users():
    """-> list of {user_id, username, first_name, last_name, role}, ACTIVE users only, ordered by user_id.
    role is the text 'admin' or 'cashier'. Never return the password."""
    return [_without_password(user) for user in _all_users()]


def add_user(first_name, last_name, username, role, password):
    """Create a user. -> the new user_id (the screen only needs it to scroll to the new row)."""
    if any(u["username"].lower() == username.lower() for u in _all_users()):
        raise ValueError("That username is already taken.")
    return _call(user_serv.createUser, first_name, last_name, username, ROLE_IDS[role], password)


def update_user(user_id, first_name, last_name, username, role, password=""):
    """Edit a user. An empty password means 'keep the current one'."""
    if any(u["username"].lower() == username.lower() and u["user_id"] != user_id for u in _all_users()):
        raise ValueError("That username is already taken.")
    _call(user_serv.updateUser, user_id, first_name, last_name, username, ROLE_IDS[role], password)


def delete_user(user_id):
    """Soft delete: is_active = 0."""
    _call(user_serv.deleteUser, user_id)


# ------------------------------------------------------------------------------------------- products
def get_categories():
    """-> list of {category_id, category_name}, ordered by name (fills the Category drop-down)."""
    return sorted(_call(product_serv.getCategories), key=lambda c: c["category_name"])


def get_products():
    """-> list of {product_id, category_id, category_name, product_name, selling_price, stock_quantity},
    ACTIVE products only, ordered by product_id."""
    names = {c["category_id"]: c["category_name"] for c in get_categories()}
    return [dict(p, category_name=names.get(p["category_id"], "")) for p in _call(product_serv.getProducts)]


def add_product(product_name, category_id, selling_price, stock_quantity):
    """Create a product. -> the new product_id."""
    return _call(product_serv.createProducts, product_name, category_id, selling_price, stock_quantity)


def update_product(product_id, product_name, category_id, selling_price, stock_quantity):

    _call(product_serv.updateProduct, product_id, product_name, category_id, selling_price, stock_quantity)


def delete_product(product_id):
    """Soft delete: is_active = 0."""
    _call(product_serv.deleteProduct, product_id)


# ----------------------------------------------------------------------------------------------- sales
# These call service/sale_service.py (the file next to this one). Write its methods and sales go live.
def get_sales(date_from=None, date_to=None):
    """-> list of {sale_id, sale_date, cashier, total_amount, amount_received, change_amount}, NEWEST first.
    date_from / date_to are datetime.date or None (inclusive)."""
    return _call(sale_serv.getSales, date_from, date_to)


def get_sale(sale_id):
    """-> one sale, same keys as get_sales()."""
    return _call(sale_serv.getSale, sale_id)


def get_sale_items(sale_id):
    """-> the lines of one sale: list of {product_name, quantity, unit_price}."""
    return _call(sale_serv.getSaleItems, sale_id)


def save_sale(user_id, lines, amount_received):
    """Record a finished sale and -> its new sale_id.
    lines = [{product_id, quantity, unit_price}, ...]. Must be ONE transaction (see SaleService.saveSale)."""
    if not lines:
        raise ValueError("Add at least one product.")
    return _call(sale_serv.saveSale, user_id, lines, amount_received)


# ------------------------------------------------------------------------------------------- dashboard
def get_dashboard():
    """-> {sales_total, sales_count, product_count, user_count, recent_sales, top_products, low_stock}.
    Built from the fresh calls above, so only getTopProducts() is extra work for the service."""
    sales = get_sales()                  # newest first
    products = get_products()
    return dict(
        sales_total=sum((s["total_amount"] for s in sales), Decimal(0)),
        sales_count=len(sales),
        product_count=len(products),
        user_count=len(_all_users()),
        recent_sales=sales[:5],
        top_products=_call(sale_serv.getTopProducts, 5),
        low_stock=sorted((dict(product_name=p["product_name"], stock_quantity=p["stock_quantity"])
                          for p in products if p["stock_quantity"] <= 10), key=lambda r: r["stock_quantity"]),
    )