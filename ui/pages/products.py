import sample_data as data  # DB: replace with your own module (see sample_data.py)
from ui.helpers import parse_money, parse_whole_number, peso, required
from ui.pages.record_page import RecordPage
from ui.record_form import Field


class ProductsPage(RecordPage):
    NOUN = "product"
    SEARCH_HINT = "Search by product name or category"
    COLUMNS = (("id", "ID", 70, "w"), ("name", "Product name", 280, "w"), ("category", "Category", 170, "w"),
               ("price", "Price", 120, "e"), ("stock", "Stock", 90, "e"))
    FIELDS = (Field("product_name", "Product name"), Field("category_id", "Category", "dropdown"),
              Field("selling_price", "Price (₱)"), Field("stock_quantity", "Stock quantity"))

    def on_show(self):
        # DB needs: all categories, ordered by name: category_id, category_name  (fills the Category drop-down)
        self.form.set_options("category_id", [(c["category_name"], c["category_id"]) for c in data.get_categories()])
        super().on_show()

    def load(self):
        # DB needs: every ACTIVE product (products.is_active = 1), ordered by product_id:
        #   product_id, category_id, category_name (JOIN categories), product_name,
        #   selling_price (DECIMAL), stock_quantity
        return data.get_products()

    def record_id(self, product):
        return product["product_id"]

    def table_values(self, product):
        return (product["product_id"], product["product_name"], product["category_name"],
                peso(product["selling_price"]), product["stock_quantity"])

    def form_values(self, product):
        return {"product_name": product["product_name"], "category_id": product["category_id"],
                "selling_price": f"{product['selling_price']:.2f}", "stock_quantity": product["stock_quantity"]}

    def search_text(self, product):
        return f"{product['product_name']} {product['category_name']}"

    def record_name(self, values):
        return values.get("product_name") or "this product"

    def _checked(self, values):
        """The form text, checked. Raises ValueError with a readable sentence."""
        if values["category_id"] is None:
            raise ValueError("Choose a category.")
        return (required(values["product_name"], "Product name", 100), values["category_id"],
                parse_money(values["selling_price"], "Price"),
                parse_whole_number(values["stock_quantity"], "Stock"))

    def create(self, values):
        name, category_id, price, stock = self._checked(values)
        # DB: INSERT INTO products (product_name, category_id, selling_price, stock_quantity) -> new product_id
        return data.add_product(name, category_id, price, stock)

    def update(self, product_id, values):
        name, category_id, price, stock = self._checked(values)
        # DB: UPDATE the same four columns WHERE product_id = ?
        data.update_product(product_id, name, category_id, price, stock)

    def remove(self, product_id):
        # DB: soft delete -> UPDATE products SET is_active = 0 WHERE product_id = ?  (old sales keep pointing at it)
        data.delete_product(product_id)
