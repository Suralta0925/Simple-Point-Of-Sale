"""repository/sale_repository.py  -  SQL ONLY. No business rules, no transactions, no ValueError.

A repository gets a connection (conn) from the service and runs one query per method.
Tables: sales, sale_items, payments (+ users, products for names).

    sales        one row per sale          sale_id, user_id (cashier), sale_date, total_amount
    sale_items   one row per product line  sale_id, product_id, quantity, unit_price
    payments     one row per sale          sale_id, amount_received, change_amount
"""


class SaleRepository:
    def __init__(self, conn):
        self._conn = conn

    def _fetch_all(self, sql, params=()):
        cursor = self._conn.cursor(dictionary=True, buffered=True)
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        cursor.close()
        return rows

    def _fetch_one(self, sql, params=()):
        rows = self._fetch_all(sql, params)
        return rows[0] if rows else None

    def _execute(self, sql, params=()):
        """-> (rows matched, new auto-increment id)"""
        cursor = self._conn.cursor(buffered=True)
        cursor.execute(sql, params)
        result = (cursor.rowcount, cursor.lastrowid)
        cursor.close()
        return result

    # ---- reads
    _SALE_SELECT = """
        SELECT s.sale_id, s.sale_date, CONCAT(u.first_name, ' ', u.last_name) AS cashier,
               s.total_amount, p.amount_received, p.change_amount
        FROM sales s
        JOIN users u    ON u.user_id = s.user_id
        JOIN payments p ON p.sale_id = s.sale_id
    """

    def find_sales(self, date_from=None, date_to_exclusive=None):
        """date_from inclusive, date_to_exclusive exclusive (both datetime/date or None). Newest first."""
        conditions, params = [], []
        if date_from is not None:
            conditions.append("s.sale_date >= %s")
            params.append(date_from)
        if date_to_exclusive is not None:
            conditions.append("s.sale_date < %s")
            params.append(date_to_exclusive)
        where = (" WHERE " + " AND ".join(conditions)) if conditions else ""
        return self._fetch_all(self._SALE_SELECT + where + " ORDER BY s.sale_id DESC", tuple(params))

    def find_sale(self, sale_id):
        """-> one dict or None"""
        return self._fetch_one(self._SALE_SELECT + " WHERE s.sale_id = %s", (sale_id,))

    def find_items(self, sale_id):
        return self._fetch_all(
            """SELECT pr.product_name, si.quantity, si.unit_price
               FROM sale_items si JOIN products pr ON pr.product_id = si.product_id
               WHERE si.sale_id = %s ORDER BY si.sale_item_id""", (sale_id,))

    def find_top_products(self, limit):
        return self._fetch_all(
            """SELECT pr.product_name,
                      CAST(SUM(si.quantity) AS SIGNED) AS quantity_sold,
                      SUM(si.quantity * si.unit_price) AS amount
               FROM sale_items si JOIN products pr ON pr.product_id = si.product_id
               GROUP BY pr.product_id, pr.product_name
               ORDER BY quantity_sold DESC LIMIT %s""", (limit,))

    def find_product_name(self, product_id):
        row = self._fetch_one("SELECT product_name FROM products WHERE product_id = %s", (product_id,))
        return row["product_name"] if row else None

    # ---- writes
    def take_stock(self, product_id, quantity):
        """Subtract stock only if enough is left. -> True if it worked, False if not enough."""
        matched, _ = self._execute(
            """UPDATE products SET stock_quantity = stock_quantity - %s
               WHERE product_id = %s AND is_active = 1 AND stock_quantity >= %s""",
            (quantity, product_id, quantity))
        return matched > 0

    def insert_sale(self, user_id, total_amount):
        """-> new sale_id (sale_date fills itself: DEFAULT current_timestamp())"""
        _, sale_id = self._execute("INSERT INTO sales (user_id, total_amount) VALUES (%s, %s)",
                                   (user_id, total_amount))
        return sale_id

    def insert_item(self, sale_id, product_id, quantity, unit_price):
        self._execute("INSERT INTO sale_items (sale_id, product_id, quantity, unit_price) VALUES (%s, %s, %s, %s)",
                      (sale_id, product_id, quantity, unit_price))

    def insert_payment(self, sale_id, amount_received, change_amount):
        self._execute("INSERT INTO payments (sale_id, amount_received, change_amount) VALUES (%s, %s, %s)",
                      (sale_id, amount_received, change_amount))