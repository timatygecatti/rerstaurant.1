"""Функции backend для мини-системы бронирования."""

from postgres_driver import PostgreSQLDriver
from models.user import User
from models.tables import Table
from models.booking import Booking


def create_tables() -> None:
    """Создать таблицы по моделям пользователей, столов и бронирований."""
    with PostgreSQLDriver() as db:
        for model in (User, Table, Booking):
            db.create_table_from_model(model)
            print(f"Таблица {model.TABLE_NAME} создана или уже существует.")


if __name__ == "__main__":
    create_tables()


def create_user(user: User) -> dict:
    """Добавить пользователя и вернуть созданную запись."""
    with PostgreSQLDriver() as db:
        return db.create(User.TABLE_NAME, user.to_record(), returning="*")


def get_user(user_id: int) -> dict | None:
    """Получить пользователя по идентификатору."""
    with PostgreSQLDriver() as db:
        return db.read_one(User.TABLE_NAME, where={"id": user_id})


def get_users() -> list[dict]:
    """Получить всех пользователей."""
    with PostgreSQLDriver() as db:
        return db.read(User.TABLE_NAME, order_by="id")


def update_user(user_id: int, data: dict) -> int:
    """Обновить указанные поля пользователя; вернуть число изменённых строк."""
    with PostgreSQLDriver() as db:
        return db.update(User.TABLE_NAME, data, where={"id": user_id})


def delete_user(user_id: int) -> int:
    """Удалить пользователя; вернуть число удалённых строк."""
    with PostgreSQLDriver() as db:
        return db.delete(User.TABLE_NAME, where={"id": user_id})


def create_restaurant_table(table: Table) -> dict:
    """Добавить стол и вернуть созданную запись."""
    with PostgreSQLDriver() as db:
        return db.create(Table.TABLE_NAME, table.to_record(), returning="*")


def get_restaurant_table(table_id: int) -> dict | None:
    """Получить стол по идентификатору."""
    with PostgreSQLDriver() as db:
        return db.read_one(Table.TABLE_NAME, where={"id": table_id})


def get_restaurant_tables() -> list[dict]:
    """Получить все столы."""
    with PostgreSQLDriver() as db:
        return db.read(Table.TABLE_NAME, order_by="id")


def update_restaurant_table(table_id: int, data: dict) -> int:
    """Обновить указанные поля стола; вернуть число изменённых строк."""
    with PostgreSQLDriver() as db:
        return db.update(Table.TABLE_NAME, data, where={"id": table_id})


def delete_restaurant_table(table_id: int) -> int:
    """Удалить стол; вернуть число удалённых строк."""
    with PostgreSQLDriver() as db:
        return db.delete(Table.TABLE_NAME, where={"id": table_id})


def create_booking(booking: Booking) -> dict:
    """Добавить бронирование и вернуть созданную запись."""
    with PostgreSQLDriver() as db:
        return db.create(Booking.TABLE_NAME, booking.to_record(), returning="*")


def get_booking(booking_id: int) -> dict | None:
    """Получить бронирование по идентификатору."""
    with PostgreSQLDriver() as db:
        return db.read_one(Booking.TABLE_NAME, where={"id": booking_id})


def get_bookings() -> list[dict]:
    """Получить все бронирования."""
    with PostgreSQLDriver() as db:
        return db.read(Booking.TABLE_NAME, order_by="id")


def update_booking(booking_id: int, data: dict) -> int:
    """Обновить указанные поля бронирования; вернуть число изменённых строк."""
    with PostgreSQLDriver() as db:
        return db.update(Booking.TABLE_NAME, data, where={"id": booking_id})


def delete_booking(booking_id: int) -> int:
    """Удалить бронирование; вернуть число удалённых строк."""
    with PostgreSQLDriver() as db:
        return db.delete(Booking.TABLE_NAME, where={"id": booking_id})
