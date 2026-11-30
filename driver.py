"""Совместимый импорт драйвера из старого имени модуля."""

from postgres_driver import PostgreSQLDriver, PostgresDriver

__all__ = ["PostgreSQLDriver", "PostgresDriver"]
