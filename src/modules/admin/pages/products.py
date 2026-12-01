from __future__ import annotations

from pydantic import ValidationError

from models import SaveProduct, first_error
from service import ServiceResponse
from ui import Field

from .record_page import RecordPage


class ProductsPage(RecordPage):
    NOUN = "product"
    SEARCH_HINT = "Search by product name or category"
    COLUMNS = (
        ("id", "ID", 70, "w"),
        ("name", "Product name", 260, "w"),
        ("category", "Category", 160, "w"),
        ("price", "Price", 110, "e"),
        ("stock", "Stock", 90, "e"),
    )
    FIELDS = (
        Field("product_name", "Product name"),
        Field("category_id", "Category", type="dropdown"),  # options are loaded from the database
        Field("selling_price", "Price (₱)"),
        Field("stock_quantity", "Stock quantity"),
    )

    def on_show(self) -> None:
        result = self.app.product_service.list_categories()
        if result.success:
            self.form.set_options("category_id", [(c.category_name, c.category_id) for c in result.data])
        super().on_show()

    def load_records(self) -> ServiceResponse:
        return self.app.product_service.list_products()

    def record_id(self, product) -> int:
        return product.product_id

    def table_values(self, product):
        return (product.product_id, product.product_name, product.category_name,
                f"₱{product.selling_price:,.2f}", product.stock_quantity)

    def form_values(self, product) -> dict:
        return {"product_name": product.product_name, "category_id": product.category_id,
                "selling_price": f"{product.selling_price:.2f}", "stock_quantity": product.stock_quantity}

    def search_text(self, product) -> str:
        return f"{product.product_name} {product.category_name}"

    def record_name(self, values: dict) -> str:
        return values.get("product_name") or "this product"

    def create(self, values: dict) -> ServiceResponse:
        try:
            data = SaveProduct(**values)
        except ValidationError as exc:
            return ServiceResponse.fail(first_error(exc))
        return self.app.product_service.create_product(data)

    def update(self, record_id: int, values: dict) -> ServiceResponse:
        try:
            data = SaveProduct(**values)
        except ValidationError as exc:
            return ServiceResponse.fail(first_error(exc))
        return self.app.product_service.update_product(record_id, data)

    def remove(self, record_id: int) -> ServiceResponse:
        return self.app.product_service.delete_product(record_id)
