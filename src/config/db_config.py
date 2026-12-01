"""MariaDB connection settings.

Edit the block below with your own values. Any of them can also be overridden by an
environment variable (handy so the password never has to be committed to git):

    QUICKMART_DB_HOST   QUICKMART_DB_PORT   QUICKMART_DB_NAME
    QUICKMART_DB_USER   QUICKMART_DB_PASSWORD   QUICKMART_DB_POOL_SIZE

The database is created for you on first run if it does not exist yet (the MariaDB user needs
the CREATE privilege for that), and the tables are created from src/database/posDB.sql.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

# ======================================================================== EDIT THESE
DB_HOST = "0.0.0.0"
DB_PORT = 3306
DB_NAME = "quickmart"        # database name
DB_USER = "quickmart"        # MariaDB username
DB_PASSWORD = "sana_pumasar_yana_na_first_sem"             # MariaDB password
POOL_SIZE = 5                # how many connections the app keeps open and re-uses
# ================================================================================

MAX_POOL_SIZE = 32  # the limit of mysql-connector's connection pool


@dataclass(frozen=True)
class DatabaseConfig:
    host: str = DB_HOST
    port: int = DB_PORT
    database: str = DB_NAME
    user: str = DB_USER
    password: str = field(default=DB_PASSWORD, repr=False)  # repr=False: never printed in logs
    pool_size: int = POOL_SIZE
    pool_name: str = "quickmart_pool"
    connect_timeout: int = 10  # seconds to wait for the server before giving up

    def __post_init__(self) -> None:
        # The name ends up inside CREATE DATABASE `name`, so only allow plain identifiers.
        if not re.fullmatch(r"[A-Za-z0-9_$]{1,64}", self.database):
            raise ValueError(
                f"Invalid database name {self.database!r}: use letters, digits, '_' or '$' (max 64)."
            )
        if not 1 <= self.pool_size <= MAX_POOL_SIZE:
            raise ValueError(f"pool_size must be between 1 and {MAX_POOL_SIZE}, got {self.pool_size}.")


def load_config() -> DatabaseConfig:
    """The values above, with any QUICKMART_DB_* environment variable taking priority."""
    env = os.environ.get
    return DatabaseConfig(
        host=env("QUICKMART_DB_HOST", DB_HOST),
        port=int(env("QUICKMART_DB_PORT", DB_PORT)),
        database=env("QUICKMART_DB_NAME", DB_NAME),
        user=env("QUICKMART_DB_USER", DB_USER),
        password=env("QUICKMART_DB_PASSWORD", DB_PASSWORD),
        pool_size=int(env("QUICKMART_DB_POOL_SIZE", POOL_SIZE)),
    )


DB_CONFIG = load_config()
