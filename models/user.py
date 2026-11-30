"""Модель пользователя для мини-системы бронирования."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """Данные пользователя; пароль хранится только в виде хеша."""

    name: str
    email: str
    phone: Optional[str] = None
    password_hash: Optional[str] = None
    id: Optional[int] = None
    created_at: Optional[datetime] = None

    TABLE_NAME = "users"

    @classmethod
    def create_table(cls, db) -> None:
        """Создать таблицу пользователей через PostgresDriver."""
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                phone TEXT UNIQUE,
                password_hash TEXT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """
        )

    def to_record(self) -> dict:
        """Вернуть поля для PostgresDriver.create(), исключая пустые значения."""
        record = {
            "name": self.name,
            "email": self.email,
            "phone": self.phone,
            "password_hash": self.password_hash,
        }
        return {key: value for key, value in record.items() if value is not None}
