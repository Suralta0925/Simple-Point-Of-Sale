"""service/sale_service.py  -  the RULES. It never writes SQL; it asks SaleRepository.

The service:  1) opens the connection / transaction   2) hands it to the repository
              3) applies the rules (totals, change, "not enough stock")   4) returns plain data or raises ValueError.
The repository: only SQL.

Needs `db.transaction()` (commit on success, rollback on error) from the Database class.
"""
from datetime import timedelta
from decimal import Decimal

from repository.sales import SaleRepository


class SaleService:
    def __init__(self, db):
        self._db = db

    # ---- reading: a short transaction just to borrow a connection
    def getSales(self, date_from=None, date_to=None):
        """date_from / date_to are datetime.date or None, both inclusive."""
        date_to_exclusive = date_to + timedelta(days=1) if date_to is not None else None  # rule: include the whole last day
        with self._db.transaction() as conn:
            return SaleRepository(conn).find_sales(date_from, date_to_exclusive)

    def getSale(self, sale_id):
        with self._db.transaction() as conn:
            sale = SaleRepository(conn).find_sale(sale_id)
        if sale is None:
            raise ValueError("Sale not found.")
        return sale

    def getSaleItems(self, sale_id):
        with self._db.transaction() as conn:
            return SaleRepository(conn).find_items(sale_id)

    def getTopProducts(self, limit=5):
        with self._db.transaction() as conn:
            return SaleRepository(conn).find_top_products(limit)

    # ---- writing: ONE transaction around all the repository calls
    def saveSale(self, user_id, lines, amount_received):
        """lines = [{product_id, quantity, unit_price}, ...] -> new sale_id. All or nothing."""
        total = sum((Decimal(l["unit_price"]) * l["quantity"] for l in lines), Decimal(0))
        if amount_received < total:
            raise ValueError("The amount received is less than the total.")

        with self._db.transaction() as conn:          # any exception inside = automatic rollback
            repo = SaleRepository(conn)
            for line in lines:
                if not repo.take_stock(line["product_id"], line["quantity"]):
                    name = repo.find_product_name(line["product_id"]) or "a product"
                    raise ValueError(f"Not enough stock for {name}.")
            sale_id = repo.insert_sale(user_id, total)
            for line in lines:
                repo.insert_item(sale_id, line["product_id"], line["quantity"], line["unit_price"])
            repo.insert_payment(sale_id, amount_received, amount_received - total)
            return sale_id