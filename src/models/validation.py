"""Turn pydantic's technical errors into one sentence a cashier or admin can read."""
from __future__ import annotations

from pydantic import ValidationError


def first_error(exc: ValidationError) -> str:
    """The first problem found, e.g. 'Price cannot be negative.' (no 'Value error, ' prefix)."""
    message = exc.errors()[0]["msg"]
    return message.removeprefix("Value error, ")
