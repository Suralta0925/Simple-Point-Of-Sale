"""Put this file in service/ (service/sale_service.py).

The skeleton runs as it is: reading methods return "nothing yet" and saveSale says it is not connected,
so the screens work and show an empty Sales page. Replace the bodies one by one with your queries.
"""
from service import Service


class SaleService(Service):

    def getSales(self, date_from=None, date_to=None):
        """-> list of dicts, NEWEST first:
             sale_id, sale_date (datetime), cashier (users.first_name + ' ' + users.last_name),
             total_amount, amount_received, change_amount (from payments)
        date_from / date_to are datetime.date or None; when given keep sales whose DATE(sale_date) is between
        them, inclusive. Tables: sales JOIN users JOIN payments."""
        return []

    def getSale(self, sale_id):
        """-> ONE dict with the same keys as getSales(). ValueError('Sale not found.') if there is none."""
        raise ValueError("Sales are not connected to the database yet.")

    def getSaleItems(self, sale_id):
        """-> list of dicts: product_name (JOIN products), quantity, unit_price.
        unit_price is sale_items.unit_price = the price WHEN IT WAS SOLD, not products.selling_price today."""
        return []

    def saveSale(self, user_id, lines, amount_received):
        """lines = [{product_id, quantity, unit_price}, ...]  ->  the new sale_id.
        ONE TRANSACTION (commit at the end, rollback if anything fails):
          1. for every line:  UPDATE products SET stock_quantity = stock_quantity - %s
                              WHERE product_id = %s AND stock_quantity >= %s
             if rowcount == 0: raise ValueError('Not enough stock for <product name>.')   (rolls everything back)
          2. INSERT INTO sales (user_id, total_amount)       total_amount = sum(unit_price * quantity)
          3. INSERT INTO sale_items (sale_id, product_id, quantity, unit_price)  one row per line
          4. INSERT INTO payments (sale_id, amount_received, change_amount)      change = received - total
        Doing the stock UPDATE first (with the 'AND stock_quantity >= %s' check) stops two cashiers from
        selling the last item twice."""
        raise ValueError("Saving sales is not connected to the database yet.")

    def getTopProducts(self, limit=5):
        """-> up to `limit` best sellers, biggest quantity first:
             product_name, quantity_sold (SUM sale_items.quantity), amount (SUM quantity * unit_price)"""
        return []
