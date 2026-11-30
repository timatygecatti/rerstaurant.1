# Инструкция к `PostgresDriverPy/driver.py`

`driver.py` — компактный драйвер-обёртка над **PostgreSQL**. Внутри используется
`psycopg2` (драйвер PostgreSQL) и `python-dotenv` (чтение `.env`). Драйвер держит
одно соединение и даёт готовые CRUD-методы без ручного SQL и без SQL-инъекций.

Точка входа пакета:

```python
from PostgresDriverPy import PostgresDriver
```

Требования:

- Python >= 3.10;
- запущенный сервер PostgreSQL;
- реквизиты подключения в `.env` (образец — `.env.example`).

Установка зависимостей:

```bash
pip install -r requirements.txt
# или
pip install -e .
```

## 1. Конфигурация `.env`

```dotenv
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=testt
POSTGRES_USER=user
POSTGRES_PASSWORD=your_password
```

`.env` добавлен в `.gitignore`, в репозитории хранится только `.env.example`.

## 2. Класс `PostgresDriver`

### 2.1. Конструктор

```python
PostgresDriver(*, host=None, port=None, dbname=None, user=None, password=None, env_file=None)
```

Соединение **не открывается сразу** (ленивое) — только при первом обращении к базе
или в `connect()`.

| Аргумент    | Что задаёт           | Переменная `.env`   | Дефолт без `.env` |
|-------------|----------------------|---------------------|-------------------|
| `host`      | хост PostgreSQL      | `POSTGRES_HOST`     | `localhost`       |
| `port`      | порт                 | `POSTGRES_PORT`     | `5432`            |
| `dbname`    | имя базы данных      | `POSTGRES_DB`       | `postgres`        |
| `user`      | роль PostgreSQL      | `POSTGRES_USER`     | `postgres`        |
| `password`  | пароль роли          | `POSTGRES_PASSWORD` | `""`              |
| `env_file`  | путь к своему `.env` | —                   | текущий `.env` / `os.environ` |

Приоритет: **явные аргументы > переменные окружения > дефолты**.
`load_dotenv(env_file)` вызывается в конструкторе.

### 2.2. Подключение и закрытие

| Метод                  | Описание                                                                                      |
|------------------------|-----------------------------------------------------------------------------------------------|
| `connect()`            | Открывает `psycopg2.connect(...)`, если соединения нет или оно закрыто; возвращает соединение |
| `close()`              | Закрывает соединение и сбрасывает ссылку                                                       |
| `__enter__` / `__exit__` | Контекстный менеджер: на входе `connect()`, на выходе `commit`+`close` (или `rollback`+`close` при ошибке) |

```python
with PostgresDriver() as db:
    ...                      # соединение открыто

# или вручную
db = PostgresDriver()
db.connect()
...
db.close()
```

## 3. Служебные методы

| Метод          | Возвращает                              | Что делает                                                        |
|----------------|-----------------------------------------|-------------------------------------------------------------------|
| `ping()`       | `{"dbname": str, "version": str}`       | `SELECT current_database(), version()` — проверка доступности БД  |
| `list_tables()`| `list[str]`                             | Имена таблиц схемы `public` из `information_schema.tables`        |

```python
db.ping()          # {'dbname': 'testt', 'version': 'PostgreSQL 16.4 ...'}
db.list_tables()   # ['tasks', 'notes', ...]
```

## 4. Сырой SQL

Подстановки `params` — это `%s`-плейсхолдеры psycopg2: позиционные (кортеж/список)
или именованные (словарь). Значения никогда не склеиваются с текстом запроса.

| Метод                                | Возвращает        | Описание                                          |
|--------------------------------------|-------------------|---------------------------------------------------|
| `execute(query, params=None)`        | `None`            | SQL без результата (DDL, `UPDATE`, ...), сразу `commit` |
| `fetch_one(query, params=None)`      | `dict \| None`    | Один ряд как `{колонка: значение}`                |
| `fetch_all(query, params=None)`      | `list[dict]`      | Все ряды списком словарей                         |

```python
db.execute("CREATE TABLE IF NOT EXISTS notes (id SERIAL PRIMARY KEY, title TEXT NOT NULL);")

db.execute("UPDATE notes SET title = %s WHERE id = %s;", ("Новый", 1))

row  = db.fetch_one("SELECT * FROM notes WHERE id = %s;", (1,))
rows = db.fetch_all("SELECT * FROM notes WHERE title LIKE %s;", ("%д%",))
```

## 5. CRUD

### 5.1. Create — `create(table, data, *, returning="id")`

`INSERT ... RETURNING` — родная возможность PostgreSQL.

```python
row    = db.create("tasks", {"title": "Купить молоко", "priority": 2}, returning="*")
new_id = db.create("tasks", {"title": "Без возврата"})["id"]   # returning="id"
```

- `data` — непустой словарь `{колонка: значение}`, иначе `ValueError`.
- Колонки, которых нет в `data`, берут значения по умолчанию из таблицы.
- `returning="*"` возвращает всю вставленную строку; любое другое имя — только эту колонку.
- Возвращает `dict | None`.

### 5.2. Read — `read(...)` / `read_one(...)`

```python
read(table, *, columns=None, where=None, order_by=None, limit=None) -> list[dict]
read_one(table, *, columns=None, where=None) -> dict | None
```

```python
rows = db.read("tasks")                                  # SELECT * FROM tasks
rows = db.read("tasks", columns=["id", "title"])         # выборка колонок
rows = db.read("tasks", where={"done": False})           # WHERE done = %s
rows = db.read("tasks", order_by="priority", limit=10)   # ORDER BY priority LIMIT 10
one  = db.read_one("tasks", where={"id": 1})             # dict | None
```

- `where` — только равенство, условия соединяются через `AND`:
  `{"a": 1, "b": "x"}` → `WHERE a = %s AND b = %s`.
- `order_by` — имя одной колонки (по возрастанию).
- `limit` приводится к `int` и подставляется через `sql.Literal`.
- Результат — список/один словарь `{колонка: значение}`.

### 5.3. Update — `update(table, data, where) -> int`

```python
changed = db.update("tasks", {"done": True}, {"id": 1})   # -> 1
```

- `data` — непустой словарь, иначе `ValueError`.
- `where` **обязателен**, иначе `ValueError` (защита от `UPDATE` всей таблицы).
- Возвращает `cur.rowcount` — число изменённых строк; сразу `commit`.

### 5.4. Delete — `delete(table, where) -> int`

```python
removed = db.delete("tasks", {"id": 1})
```

- `where` обязателен (та же защита).
- Возвращает число удалённых строк (`rowcount`); сразу `commit`.

## 6. Транзакции

- Каждый пишущий метод (`execute`, `create`, `update`, `delete`) **сам делает `commit`**
  после выполнения — изменения сразу видны другим соединениям.
- Чтение (`fetch_one`, `fetch_all`, `ping`, `read`, `read_one`, `list_tables`) — без коммита.
- При выходе из `with`:
  - без ошибки — `commit` (обычно уже нечего коммитить) и `close()`;
  - с ошибкой — `rollback` незакоммиченного и `close()`.
- Если ошибка возникла внутри метода **до** его `commit`, изменения этой операции
  не сохраняются. Обязательно закройте драйвер (`with` или `close()`), иначе останется
  незавершённая транзакция.

## 7. Безопасность

- Имена таблиц/колонок подставляются через `sql.Identifier`, значения — через
  `sql.Placeholder` (`%s`): SQL-инъекции исключены.
- `update()` / `delete()` без `where` запрещены на уровне драйвера.
- `limit` приводится к `int` — инъекция через него невозможна.
- Реквизиты хранятся в `.env` (в `.gitignore`), в репозитории — только `.env.example`.

## 8. Ограничения

- `where` — только равенство (`=`), условия `AND`; без `LIKE`, `>`, `IN`, `OR` —
  для них используйте сырой SQL (`execute`/`fetch_all`).
- `order_by` — одна колонка, только по возрастанию; `DESC`, `OFFSET`, `JOIN`,
  `GROUP BY` — только сырым SQL.
- Одно соединение на объект, **не потокобезопасен**: не передавайте один экземпляр
  в несколько потоков.
- Пул соединений в драйвер не входит (при необходимости — `psycopg2.pool`).

## 9. Короткий пример

```python
from PostgresDriverPy import PostgresDriver

with PostgresDriver() as db:
    print(db.ping())

    db.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id SERIAL PRIMARY KEY,
            title TEXT NOT NULL,
            priority INT NOT NULL DEFAULT 1,
            done BOOLEAN NOT NULL DEFAULT FALSE,
            created_at TIMESTAMP NOT NULL DEFAULT now()
        );
    """)

    task = db.create("tasks", {"title": "Прочитать инструкцию"}, returning="*")
    db.update("tasks", {"done": True}, {"id": task["id"]})

    for row in db.read("tasks", order_by="priority"):
        print(row)

    db.delete("tasks", {"id": task["id"]})
```

Полноценный пример с двумя связанными таблицами (`users` / `notes`) — в `main.py`.
