from encodings.punycode import selective_len

from pydantic import BaseModel

from models import CreateProduct
from repository import Repository


class Products(Repository):

    def getCategories(self):

        cursor = self._cursor()
        try:
            cursor.execute("""select category_id, category_name from categories""")
            return self._fetchAll(cursor)
        finally:
            cursor.close()

    def readAll(self):
        cursor = self._cursor()
        try:
            cursor.execute("""
                select product_id, category_id, product_name, selling_price, stock_quantity
                from products where is_active = 1""")
            return self._fetchAll(cursor)
        finally:
            cursor.close()

    def create(self, product: CreateProduct):
        cursor = self._cursor()
        try:
            cursor.execute(
                """
                insert into products(category_id, product_name, selling_price, stock_quantity)
                    values (?,?,?,?)
                """,
                (
                    product.category_id,
                    product.product_name,
                    product.selling_price,
                    product.stock_quantity
                )
            )
        finally:
            cursor.close()

    # (product_id, product_name, category_id, selling_price, stock_quantity)
    def update(self, table_id ,data: CreateProduct):
        cursor = self._cursor()
        try:
            cursor.execute("""update products set product_name = ?, category_id=?, selling_price=?, stock_quantity=? where product_id = ?""",
                           (
                            data.product_name,
                            data.category_id,
                            data.selling_price,
                            data.stock_quantity,
                            table_id
                            )
                           )
            return self._fetchAll(cursor)
        finally:
            cursor.close()

    def delete(self, table_id):
        cursor = self._cursor()
        try:
            cursor.execute("update from products set is_active=0 where product_id=?",(table_id,))
        finally:
            cursor.close()
