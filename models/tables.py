"""Модель отдельного стола в ресторане."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class RestaurantTable:
    """Один стол ресторана с номером и числом посадочных мест."""

    number: int
    capacity: int
    id: Optional[int] = None
    location: Optional[str] = None
    is_active: bool = True
    smoking_allowed: bool = False
    has_view: bool = False
    created_at: Optional[datetime] = None

    TABLE_NAME = "restaurant_tables"

    @classmethod
    def create_table(cls, db) -> None:
        """Создать таблицу столов через PostgresDriver."""
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS restaurant_tables (
                id SERIAL PRIMARY KEY,
                number INTEGER NOT NULL UNIQUE CHECK (number > 0),
                capacity INTEGER NOT NULL CHECK (capacity > 0),
                location TEXT,
                is_active BOOLEAN NOT NULL DEFAULT TRUE,
                smoking_allowed BOOLEAN NOT NULL DEFAULT FALSE,
                has_view BOOLEAN NOT NULL DEFAULT FALSE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """
        )
        # Добавляем новые свойства столов и в уже созданную базу.
        db.execute(
            "ALTER TABLE restaurant_tables "
            "ADD COLUMN IF NOT EXISTS smoking_allowed BOOLEAN NOT NULL DEFAULT FALSE;"
        )
        db.execute(
            "ALTER TABLE restaurant_tables "
            "ADD COLUMN IF NOT EXISTS has_view BOOLEAN NOT NULL DEFAULT FALSE;"
        )

    def to_record(self) -> dict:
        """Вернуть поля для PostgresDriver.create()."""
        record = {
            "number": self.number,
            "capacity": self.capacity,
            "location": self.location,
            "is_active": self.is_active,
            "smoking_allowed": self.smoking_allowed,
            "has_view": self.has_view,
        }
        return {key: value for key, value in record.items() if value is not None}


# Короткое имя модели, используемое в backend и совместимое с прежним кодом.
Table = RestaurantTable
