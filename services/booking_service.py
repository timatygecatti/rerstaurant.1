"""Сервисный слой мини-системы бронирования."""

from __future__ import annotations

from datetime import datetime

from postgres_driver import PostgreSQLDriver
from models.booking import Booking
from models.tables import RestaurantTable
from models.user import User


class BookingService:
    """Связывает модели пользователей, столов и бронирований с драйвером БД."""

    def __init__(self, db: PostgreSQLDriver):
        self.db = db

    def initialize_database(self) -> None:
        """Создать таблицы в порядке, необходимом для внешних ключей."""
        self.db.create_tables()

    def create_user(self, user: User) -> dict:
        return self.db.create(User.TABLE_NAME, user.to_record(), returning="*")

    def create_table(self, table: RestaurantTable) -> dict:
        return self.db.create(
            RestaurantTable.TABLE_NAME, table.to_record(), returning="*"
        )

    def create_booking(
        self,
        *,
        user_id: int,
        table_id: int,
        starts_at: datetime,
        ends_at: datetime,
        guests_count: int,
    ) -> dict:
        """Создать бронирование, проверив существование и вместимость стола."""
        table = self.db.read_one(
            RestaurantTable.TABLE_NAME,
            where={"id": table_id, "is_active": True},
        )
        if table is None:
            raise ValueError("Стол не найден или отключён")
        if guests_count > table["capacity"]:
            raise ValueError("Количество гостей превышает вместимость стола")

        booking = Booking(
            user_id=user_id,
            table_id=table_id,
            starts_at=starts_at,
            ends_at=ends_at,
            guests_count=guests_count,
        )
        return self.db.create(Booking.TABLE_NAME, booking.to_record(), returning="*")

    def list_bookings(self) -> list[dict]:
        """Получить бронирования вместе с именем пользователя и номером стола."""
        return self.db.fetch_all(
            """
            SELECT b.id, b.starts_at, b.ends_at, b.guests_count, b.status,
                   u.name AS user_name, t.number AS table_number
            FROM bookings AS b
            JOIN users AS u ON u.id = b.user_id
            JOIN restaurant_tables AS t ON t.id = b.table_id
            ORDER BY b.starts_at, b.id;
            """
        )
