"""Product and category business rules. Same shape as UserService: every method returns a ServiceResponse."""
from __future__ import annotations

from database import Database, DatabaseError, IntegrityError
from models import SaveProduct
from repository import CategoryRepo, ProductRepo

from .service_response import ServiceResponse


class ProductService:
    def __init__(self, db: Database):
        self._db = db

    # ------------------------------------------------------------------ queries
    def list_products(self) -> ServiceResponse:
        """On success, `data` is a list[ProductModel]."""
        try:
            with self._db.transaction() as conn:
                products = ProductRepo(conn).get_all()
        except DatabaseError as exc:
            return ServiceResponse.fail("Could not load products.", error=exc)
        return ServiceResponse.ok(data=products)

    def list_categories(self) -> ServiceResponse:
        """On success, `data` is a list[CategoryModel]."""
        try:
            with self._db.transaction() as conn:
                categories = CategoryRepo(conn).get_all()
        except DatabaseError as exc:
            return ServiceResponse.fail("Could not load categories.", error=exc)
        return ServiceResponse.ok(data=categories)

    # ----------------------------------------------------------------- commands
    def create_product(self, product: SaveProduct) -> ServiceResponse:
        """On success, `data` is the new product's id."""
        try:
            with self._db.transaction() as conn:
                product_id = ProductRepo(conn).create(product)
        except IntegrityError as exc:
            return ServiceResponse.fail("That category does not exist.", error=exc)
        except DatabaseError as exc:
            return ServiceResponse.fail("Unable to create product.", error=exc)
        return ServiceResponse.ok("Successfully created product.", data=product_id)

    def update_product(self, product_id: int, product: SaveProduct) -> ServiceResponse:
        try:
            with self._db.transaction() as conn:
                updated = ProductRepo(conn).update(product_id, product)
        except IntegrityError as exc:
            return ServiceResponse.fail("That category does not exist.", error=exc)
        except DatabaseError as exc:
            return ServiceResponse.fail("Unable to update product.", error=exc)
        if not updated:
            return ServiceResponse.fail("Product not found.")
        return ServiceResponse.ok("Successfully updated product.")

    def delete_product(self, product_id: int) -> ServiceResponse:
        """Soft delete (it disappears from the list; past sales keep pointing at it)."""
        try:
            with self._db.transaction() as conn:
                deleted = ProductRepo(conn).deactivate(product_id)
        except DatabaseError as exc:
            return ServiceResponse.fail("Unable to delete product.", error=exc)
        if not deleted:
            return ServiceResponse.fail("Product not found.")
        return ServiceResponse.ok("Successfully deleted product.")
