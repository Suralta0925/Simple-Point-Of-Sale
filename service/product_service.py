from models import CreateProduct
from repository import Products
from service import Service


class ProductService(Service):

    def getCategories(self):
        with self._db.transaction() as conn:
            return Products(conn).getCategories()

    def getProducts(self):
        with self._db.transaction() as conn:
            return Products(conn).readAll()

    # (product_id, product_name, category_id, selling_price, stock_quantity)
    def createProducts(self, product_name, category_id, selling_price, stock_quantity):
        product_model = CreateProduct(
            category_id=category_id,
            product_name=product_name,
            selling_price=selling_price,
            stock_quantity=stock_quantity
        )
        with self._db.transaction() as conn:
            Products(conn).create(product_model)


    def updateProduct(self, product_id, product_name, category_id, selling_price, stock_quantity):
        product_model = CreateProduct(
            category_id=category_id,
            product_name=product_name,
            selling_price=selling_price,
            stock_quantity=stock_quantity
        )

        with self._db.transaction() as conn:
            Products(conn).update(product_id, product_model)

    def deleteProduct(self, product_id):
        with self._db.transaction() as conn:
            Products(conn).delete(product_id)

