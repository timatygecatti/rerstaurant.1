"""Модель бронирования стола в ресторане."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Booking:
    """Одно бронирование, связанное с пользователем и ресторанным столом."""

    user_id: int
    table_id: int
    starts_at: datetime
    ends_at: datetime
    guests_count: int
    id: Optional[int] = None
    status: str = "pending"
    created_at: Optional[datetime] = None

    TABLE_NAME = "bookings"

    @classmethod
    def create_table(cls, db) -> None:
        """Создать таблицу бронирований с внешними ключами на users и restaurant_tables."""
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS bookings (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL
                    REFERENCES users(id) ON DELETE RESTRICT,
                table_id INTEGER NOT NULL
                    REFERENCES restaurant_tables(id) ON DELETE RESTRICT,
                starts_at TIMESTAMPTZ NOT NULL,
                ends_at TIMESTAMPTZ NOT NULL,
                guests_count INTEGER NOT NULL CHECK (guests_count > 0),
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'confirmed', 'cancelled', 'completed')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                CHECK (ends_at > starts_at)
            );
            """
        )

    def to_record(self) -> dict:
        """Вернуть поля для создания записи через PostgresDriver."""
        return {
            "user_id": self.user_id,
            "table_id": self.table_id,
            "starts_at": self.starts_at,
            "ends_at": self.ends_at,
            "guests_count": self.guests_count,
            "status": self.status,
        }
