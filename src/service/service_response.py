from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ServiceResponse:
    """What every service method returns, so views never have to guess.

        result = service.login(...)
        if not result.success:
            show(result.message)
        user = result.data
    """

    success: bool
    message: str = ""
    data: Any = None
    error: Exception | None = None

    @classmethod
    def ok(cls, message: str = "", data: Any = None) -> ServiceResponse:
        return cls(True, message, data)

    @classmethod
    def fail(cls, message: str, error: Exception | None = None) -> ServiceResponse:
        return cls(False, message, error=error)

    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "message": self.message,
            "data": self.data,
            "error": self.error,
        }
