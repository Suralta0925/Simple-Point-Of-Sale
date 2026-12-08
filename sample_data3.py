"""THROW-AWAY DEMO DATA, so the screens run before the database is connected.

Every function below is something your real code (service/ -> repository/ -> database/) has to provide.
The screens call them through ONE import line, e.g. in ui/pages/users.py:

        import sample_data as data        # DB: later change to your own module

so when your service has functions with the same names and the same return shapes, you swap that line and
delete this file.

Conventions
  * Rows are plain dicts. The keys are the column names the UI reads.
  * Money is Decimal (what DECIMAL columns give you), dates are datetime (what DATETIME columns give you).
  * When something cannot be done, raise ValueError("a sentence the user can read"). The screens show it
    in the message area. Translate database errors into these yourself (e.g. duplicate username -> ValueError).
  * "Delete" means soft delete (is_active = 0), because old sales still point at the user / product.
"""
from datetime import datetime, timedelta
from decimal import Decimal

from database import Database
from service import UserService
from service.product_service import ProductService

db = Database()
user_serv = UserService(db)
product_serv = ProductService(db)
roles = {'admin': 1, 'cashier': 2}


# ---------------------------------------------------------------------------------- the fake tables
_users = user_serv.getAllUsers()
_categories = product_serv.getCategories()
_products = product_serv.getProducts()
_sales = []        # one dict per sale: sale_id, sale_date, user_id, total_amount, amount_received, change_amount
_sale_items = []   # one dict per line: sale_id, product_id, quantity, unit_price


def _next_id(rows, key):
    return max([r[key] for r in rows], default=0) + 1


def _product(product_id):
    return next(p for p in _products if p["product_id"] == product_id)


def _full_name(user_id):
    user = next(u for u in _users if u["user_id"] == user_id)
    return f"{user['first_name']} {user['last_name']}"


# ---------------------------------------------------------------------------------------------- users
def login(username, password):
    """-> the user as a dict {user_id, username, first_name, last_name, role}, or None if wrong.
    DB needs: the ACTIVE user with this username (is_active = 1) joined with roles.role_name AS role,
    and a check of the password against password_hash (bcrypt or whatever you decide)."""
    for u in _users:
        if u["username"] == username and u["password"] == password:
            return {k: v for k, v in u.items() if k != "password"}
    return None


def get_users():
    """-> list of {user_id, username, first_name, last_name, role}, ACTIVE users only, ordered by user_id.
    role is the text 'admin' or 'cashier' (roles.role_name). Never return the password."""
    return [{k: v for k, v in u.items() if k != "password"} for u in _users]


def add_user(first_name, last_name, username, role, password):
    """Create a user. -> the new user_id. ValueError('That username is already taken.') on a duplicate."""
    if any(u["username"].lower() == username.lower() for u in _users):
        raise ValueError("That username is already taken.")
    user_id = _next_id(_users, "user_id")
    _users.append(dict(user_id=user_id, username=username, password=password,
                       first_name=first_name, last_name=last_name, role=role))
    roles = {'admin': 1, 'cashier': 2}
    user_serv.createUser(first_name, last_name, username, roles[role], password)
    return user_id


def update_user(user_id, first_name, last_name, username, role, password=""):
    """Edit a user. An empty password means 'keep the current one'. Same ValueError for a duplicate username."""
    if any(u["username"].lower() == username.lower() and u["user_id"] != user_id for u in _users):
        raise ValueError("That username is already taken.")
    user = next(u for u in _users if u["user_id"] == user_id)
    user.update(first_name=first_name, last_name=last_name, username=username, role=role)

    if password:
        user["password"] = password
    user_serv.updateUser(user_id, first_name, last_name, username, roles[role], password)


def delete_user(user_id):
    """Soft delete: is_active = 0."""
    _users[:] = [u for u in _users if u["user_id"] != user_id]
    user_serv.deleteUser(user_id)


# ------------------------------------------------------------------------------------------- products
def get_categories():
    """-> list of {category_id, category_name}, ordered by name (fills the Category drop-down)."""
    return sorted(_categories, key=lambda c: c["category_name"])


def get_products():
    """-> list of {product_id, category_id, category_name, product_name, selling_price, stock_quantity},
    ACTIVE products only (is_active = 1), ordered by product_id. category_name comes from a JOIN."""
    names = {c["category_id"]: c["category_name"] for c in _categories}
    return [dict(p, category_name=names[p["category_id"]]) for p in _products]


def add_product(product_name, category_id, selling_price, stock_quantity):
    """Create a product. -> the new product_id."""
    product_id = _next_id(_products, "product_id")
    _products.append(dict(product_id=product_id, category_id=category_id, product_name=product_name,
                          selling_price=selling_price, stock_quantity=stock_quantity))
    product_serv.createProducts(product_name, category_id, selling_price, stock_quantity)
    return product_id


def update_product(product_id, product_name, category_id, selling_price, stock_quantity):
    _product(product_id).update(product_name=product_name, category_id=category_id,
                                selling_price=selling_price, stock_quantity=stock_quantity)
    product_serv.updateProduct(product_id, product_name, category_id, selling_price, stock_quantity)


def delete_product(product_id):
    """Soft delete: is_active = 0."""
    _products[:] = [p for p in _products if p["product_id"] != product_id]
    product_serv.deleteProduct(product_id)


# ----------------------------------------------------------------------------------------------- sales
def _sale_view(sale):
    return dict(sale, cashier=_full_name(sale["user_id"]))


def get_sales(date_from=None, date_to=None):
    """-> list of {sale_id, sale_date, cashier, total_amount, amount_received, change_amount}, NEWEST first.
    date_from / date_to are datetime.date or None; when given, keep sales whose date is between them (inclusive).
    DB needs: sales JOIN users (cashier = first_name + ' ' + last_name) JOIN payments (amount_received, change_amount)."""
    rows = [s for s in _sales
            if (date_from is None or s["sale_date"].date() >= date_from)
            and (date_to is None or s["sale_date"].date() <= date_to)]
    return [_sale_view(s) for s in sorted(rows, key=lambda s: s["sale_id"], reverse=True)]


def get_sale(sale_id):
    """-> one sale, same keys as get_sales()."""
    return _sale_view(next(s for s in _sales if s["sale_id"] == sale_id))


def get_sale_items(sale_id):
    """-> the lines of one sale: list of {product_name, quantity, unit_price}.
    DB needs: sale_items JOIN products (product_name). unit_price is the price AT THE TIME of the sale
    (sale_items.unit_price), not the product's current price."""
    return [dict(product_name=_product(i["product_id"])["product_name"], quantity=i["quantity"],
                 unit_price=i["unit_price"]) for i in _sale_items if i["sale_id"] == sale_id]


def save_sale(user_id, lines, amount_received):
    """Record a finished sale and -> its new sale_id. lines = [{product_id, quantity, unit_price}, ...].
    DB needs ONE TRANSACTION that: checks stock, inserts sales (total_amount = sum of lines), inserts one
    sale_items row per line, inserts payments (amount_received, change_amount) and subtracts the quantities
    from products.stock_quantity. If anything fails, undo everything.
    ValueError('Not enough stock for <product>.') when a product does not have enough left."""
    for line in lines:
        product = _product(line["product_id"])
        if product["stock_quantity"] < line["quantity"]:
            raise ValueError(f"Not enough stock for {product['product_name']}.")
    sale_id = _next_id(_sales, "sale_id")
    total = sum(l["unit_price"] * l["quantity"] for l in lines)
    for line in lines:
        _product(line["product_id"])["stock_quantity"] -= line["quantity"]
        _sale_items.append(dict(sale_id=sale_id, product_id=line["product_id"],
                                quantity=line["quantity"], unit_price=line["unit_price"]))
    _sales.append(dict(sale_id=sale_id, sale_date=datetime.now(), user_id=user_id, total_amount=total,
                       amount_received=amount_received, change_amount=amount_received - total))
    return sale_id


# ------------------------------------------------------------------------------------------- dashboard
def get_dashboard():
    """-> {sales_total, sales_count, product_count, user_count, recent_sales, top_products, low_stock}
       sales_total    sum of sales.total_amount (all time)
       sales_count    number of sales
       product_count  number of ACTIVE products          user_count  number of ACTIVE users
       recent_sales   the 5 newest sales, same keys as get_sales()
       top_products   up to 5 best sellers: [{product_name, quantity_sold, amount}] by quantity sold
       low_stock      ACTIVE products with stock_quantity <= 10: [{product_name, stock_quantity}], lowest first"""
    sold = {}
    for item in _sale_items:
        row = sold.setdefault(item["product_id"], dict(product_name=_product(item["product_id"])["product_name"],
                                                       quantity_sold=0, amount=Decimal(0)))
        row["quantity_sold"] += item["quantity"]
        row["amount"] += item["unit_price"] * item["quantity"]
    return dict(
        sales_total=sum((s["total_amount"] for s in _sales), Decimal(0)),
        sales_count=len(_sales),
        product_count=len(_products),
        user_count=len(_users),
        recent_sales=get_sales()[:5],
        top_products=sorted(sold.values(), key=lambda r: r["quantity_sold"], reverse=True)[:5],
        low_stock=sorted((dict(product_name=p["product_name"], stock_quantity=p["stock_quantity"])
                          for p in _products if p["stock_quantity"] <= 10), key=lambda r: r["stock_quantity"]),
    )