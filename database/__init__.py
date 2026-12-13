"""Database package for Smart Interview Practice Assistant."""

from database.db import (
    DEFAULT_DB_PATH,
    DatabaseManager,
    get_db_manager,
)

__all__ = ["DEFAULT_DB_PATH", "DatabaseManager", "get_db_manager"]
