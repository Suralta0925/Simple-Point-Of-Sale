from decimal import Decimal, InvalidOperation

from pydantic import BaseModel, field_validator

MAX_PRICE = Decimal("99999999.99")  # products.selling_price is DECIMAL(10, 2)
MAX_STOCK = 2_147_483_647           # products.stock_quantity is INT


class CategoryModel(BaseModel):
    category_id: int
    category_name: str


class ProductModel(BaseModel):
    """A product as stored in the database (joined with its category name)."""

    product_id: int
    category_id: int
    category_name: str
    product_name: str
    selling_price: Decimal
    stock_quantity: int


class SaveProduct(BaseModel):
    """What the product form provides (used for both add and edit). Text typed in the form is accepted
    as-is: '1,250.50' and '₱25' are fine for the price."""

    product_name: str
    category_id: int
    selling_price: Decimal
    stock_quantity: int

    @field_validator("product_name")
    @classmethod
    def _name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Product name is required.")
        if len(value) > 100:
            raise ValueError("Product name must be at most 100 characters.")
        return value

    @field_validator("category_id", mode="before")
    @classmethod
    def _category(cls, value):
        if value in (None, ""):
            raise ValueError("Choose a category.")
        return value

    @field_validator("selling_price", mode="before")
    @classmethod
    def _price(cls, value) -> Decimal:
        if isinstance(value, str):
            value = value.replace(",", "").replace("₱", "").strip()
        try:
            price = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError("Price must be a number, for example 25.50.") from None
        if not price.is_finite():
            raise ValueError("Price must be a number, for example 25.50.")
        if price < 0:
            raise ValueError("Price cannot be negative.")
        if price.as_tuple().exponent < -2:
            raise ValueError("Price can have at most 2 decimal places.")
        if price > MAX_PRICE:
            raise ValueError("Price is too large.")
        return price

    @field_validator("stock_quantity", mode="before")
    @classmethod
    def _stock(cls, value) -> int:
        try:
            stock = int(str(value).strip())
        except ValueError:
            raise ValueError("Stock must be a whole number, for example 24.") from None
        if stock < 0:
            raise ValueError("Stock cannot be negative.")
        if stock > MAX_STOCK:
            raise ValueError("Stock is too large.")
        return stock
