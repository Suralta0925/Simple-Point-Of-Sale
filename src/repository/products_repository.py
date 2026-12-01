from __future__ import annotations

from models import ProductModel, SaveProduct

from .repository import Repository


class ProductRepo(Repository):
    _SELECT = """
        SELECT p.product_id, p.category_id, c.category_name, p.product_name,
               p.selling_price, p.stock_quantity
        FROM products p
        JOIN categories c ON c.category_id = p.category_id
        WHERE p.is_active = 1
    """

    def get_by_id(self, product_id: int) -> ProductModel | None:
        return self._fetch_one(ProductModel, self._SELECT + " AND p.product_id = %s", (product_id,))

    def get_all(self) -> list[ProductModel]:
        return self._fetch_all(ProductModel, self._SELECT + " ORDER BY p.product_id")

    def create(self, product: SaveProduct) -> int:
        result = self._execute(
            """
            INSERT INTO products (category_id, product_name, selling_price, stock_quantity)
            VALUES (%s, %s, %s, %s)
            """,
            (product.category_id, product.product_name, product.selling_price, product.stock_quantity),
        )
        return result.lastrowid

    def update(self, product_id: int, product: SaveProduct) -> bool:
        result = self._execute(
            """
            UPDATE products
            SET category_id = %s, product_name = %s, selling_price = %s, stock_quantity = %s
            WHERE product_id = %s AND is_active = 1
            """,
            (product.category_id, product.product_name, product.selling_price,
             product.stock_quantity, product_id),
        )
        return result.rowcount > 0

    def deactivate(self, product_id: int) -> bool:
        """Soft delete: the row stays (old sales keep pointing at it)."""
        result = self._execute(
            "UPDATE products SET is_active = 0 WHERE product_id = %s AND is_active = 1", (product_id,)
        )
        return result.rowcount > 0
