from pydantic import BaseModel


class CreateUser(BaseModel):
    username: str
    first_name: str
    last_name: str
    password: str
    role: int

class CreateProduct(BaseModel):
    category_id: int
    product_name: str
    selling_price: float
    stock_quantity: int
