from __future__ import annotations

from models import CategoryModel

from .repository import Repository


class CategoryRepo(Repository):
    def get_all(self) -> list[CategoryModel]:
        return self._fetch_all(CategoryModel, "SELECT category_id, category_name FROM categories ORDER BY category_name")
