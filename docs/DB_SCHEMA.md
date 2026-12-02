# Схема БД: единственный источник истины — Alembic

> Документ закрывает пункт приёмки issue #5 «Agreed target schema documented
> before changes» и фиксирует схему, которая создаётся цепочкой миграций
> `migrations/versions/`. Любое расхождение с `db/models.py` ловится тестами
> `tests/test_schema_alignment.py`.

## 1. Правило

- Схема продакшена создаётся **только** командой `alembic upgrade head`.
- `Base.metadata.create_all()` (`db/crud.py::init_db`) — удобство разработки;
  он создаёт отсутствующие таблицы целиком, но **не** изменяет уже
  существующие, поэтому маскирует дрейф моделей и миграций (issue #7).
- Любое изменение моделей сопровождается миграцией; `compare_metadata()`
  между мигрированной БД и `Base.metadata` должен быть пустым (это проверяет
  `test_migrated_schema_matches_orm_metadata`).

## 2. Цепочка миграций

| # | Revision | Файл | Что делает |
|---|---|---|---|
| 1 | `138da28f5512` | `initial_schema` | Создаёт `users`, `document_types`, `orders`, `order_items` |
| 2 | `30bb282a56ef` | `add_tracking_number_to_orders` | `orders.tracking_number` |
| 3 | `a1b2c3d4e5f6` | `remove_personal_data_fields` | Удаляет legacy ПД-колонки (идемпотентно) |
| 4 | `5a6b7c8d9e0f` | `add_currency_to_orders` | `orders.currency` (default `EUR`) |
| 5 | `c4f1a9d7b2e3` | `align_models_with_migrations` | `users.language`, `document_types.created_at`, удаление дублирующих индексов |

## 3. Решения по полям (issue #5)

### 3.1 Добавлено миграцией (используется кодом)

| Поле | Тип / ограничения | Почему оставляем |
|---|---|---|
| `users.language` | `VARCHAR(10) NOT NULL DEFAULT 'en'` | Читается/пишется в `db/crud.py::update_user_language`, используется i18n (`tests/test_crud.py` проверяет default `"en"`). |
| `document_types.created_at` | `DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP` | Колонка есть в модели; нужна для аудита создания типа документа. |

### 3.2 Удалено из моделей (не создаётся миграцией)

| Поле | Почему удалено |
|---|---|
| `users.phone` | Не используется ни одним обработчиком/CRUD. Телефон — персональные данные; минимизация по 152-ФЗ: контакт собирается один раз на заказ и хранится только в `orders.delivery_phone`. |
| `document_types.description_uk` | Нет ни одного потребителя (ни шаблоны, ни роутинг). |
| `document_types.description_ru` | Нет ни одного потребителя. |
| `document_types.target_chat_id` | Не используется: маршрутизация берётся из `ROUTING`/`ROUTING_KEYS` (`config_runtime.py`). |

Ни одно персональное поле из `a1b2c3d4e5f6` (`passport_number`, `inn`,
`snils`, `registration_address`, `date_of_birth`) не возвращается —
это проверяет `test_personal_data_columns_are_absent_from_migrated_schema`.

### 3.3 Выровнено в моделях под уже существующие миграции (DDL не меняется)

| Поле | В миграции | Было в модели | Стало в модели |
|---|---|---|---|
| `users.username` | `NOT NULL`, unique | nullable | `NOT NULL` |
| `users.role` | `VARCHAR(50)` | `VARCHAR(20)` | `VARCHAR(50)` |
| `document_types.name_en` | `NOT NULL` | nullable | `NOT NULL` (заполняется в `init_default_document_types`) |
| `orders.status` | `VARCHAR(50)` | `VARCHAR(20)` | `VARCHAR(50)` |
| `orders.payment_method` | `VARCHAR(50)` | `VARCHAR(20)` | `VARCHAR(50)` |
| `orders.delivery_phone` | `VARCHAR(255)` | `VARCHAR(20)` | `VARCHAR(255)` |
| `orders.delivery_paczkomat` | `VARCHAR(255)` | `VARCHAR(100)` | `VARCHAR(255)` |
| `orders.user_id` | FK → `users.id` | без FK | `ForeignKey("users.id")` |
| `order_items.order_id` | FK → `orders.id` + индекс | без FK | `ForeignKey("orders.id")`, `index=True` |
| `order_items.created_at` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` | отсутствовало | добавлено в модель |

## 4. Индексы

Initial-миграция создавала явные индексы, дублирующие неявные индексы
`PRIMARY KEY` / `UNIQUE`:

| Индекс | Статус | Причина |
|---|---|---|
| `ix_users_id`, `ix_orders_id`, `ix_order_items_id`, `ix_document_types_id` | удалены в `c4f1a9d7b2e3` | дублируют PK |
| `ix_document_types_code`, `ix_orders_order_id` | удалены в `c4f1a9d7b2e3` | дублируют `UNIQUE` |
| `ix_order_items_order_id` | сохранён, объявлен в модели (`index=True`) | ускоряет выборку позиций заказа |

Удаление индексов обратимо: `downgrade` миграции `c4f1a9d7b2e3` создаёт их
заново.

## 5. Целевая схема (после `alembic upgrade head`)

### `users`

| Колонка | Тип | Nullable | Примечание |
|---|---|---|---|
| `id` | INTEGER | no | PK, autoincrement |
| `username` | VARCHAR(255) | no | UNIQUE |
| `chat_id` | INTEGER | yes | Telegram chat id |
| `role` | VARCHAR(50) | no | default `'user'` |
| `language` | VARCHAR(10) | no | default `'en'` |
| `created_at` | DATETIME | no | default `CURRENT_TIMESTAMP` |
| `updated_at` | DATETIME | no | default `CURRENT_TIMESTAMP` |

### `document_types`

| Колонка | Тип | Nullable | Примечание |
|---|---|---|---|
| `id` | INTEGER | no | PK, autoincrement |
| `code` | VARCHAR(50) | no | UNIQUE |
| `name_uk` | VARCHAR(255) | no | |
| `name_ru` | VARCHAR(255) | no | |
| `name_en` | VARCHAR(255) | no | |
| `price` | INTEGER | no | |
| `is_active` | BOOLEAN | no | default `1` |
| `created_at` | DATETIME | no | default `CURRENT_TIMESTAMP` |

### `orders`

| Колонка | Тип | Nullable | Примечание |
|---|---|---|---|
| `id` | INTEGER | no | PK, autoincrement |
| `order_id` | VARCHAR(50) | no | UNIQUE, номер `ORDER_YYYYMMDD_XXXX` |
| `user_id` | INTEGER | no | FK → `users.id` (`fk_orders_user_id`) |
| `status` | VARCHAR(50) | no | default `'pending'` |
| `total_price` | INTEGER | no | |
| `currency` | VARCHAR(20) | no | default `'EUR'` |
| `payment_method` | VARCHAR(50) | yes | |
| `payment_proof_file_id` | VARCHAR(255) | yes | только Telegram `file_id` |
| `delivery_name` | VARCHAR(255) | yes | |
| `delivery_phone` | VARCHAR(255) | yes | |
| `delivery_email` | VARCHAR(255) | yes | |
| `delivery_paczkomat` | VARCHAR(255) | yes | |
| `tracking_number` | VARCHAR(100) | yes | |
| `documents_json` | TEXT | yes | JSON состава заказа |
| `created_at` | DATETIME | no | default `CURRENT_TIMESTAMP` |
| `updated_at` | DATETIME | no | default `CURRENT_TIMESTAMP` |

### `order_items`

| Колонка | Тип | Nullable | Примечание |
|---|---|---|---|
| `id` | INTEGER | no | PK, autoincrement |
| `order_id` | INTEGER | no | FK → `orders.id` (`fk_order_items_order_id`), индекс |
| `document_type` | VARCHAR(50) | no | ссылается на `document_types.code` |
| `quantity` | INTEGER | no | |
| `unit_price` | INTEGER | no | |
| `data_json` | TEXT | yes | JSON заполненных полей |
| `created_at` | DATETIME | no | default `CURRENT_TIMESTAMP` |

## 6. Известное ограничение (PostgreSQL)

Модели объявляют `DateTime(timezone=True)`, а миграции — `sa.DateTime()`
(`TIMESTAMP WITHOUT TIME ZONE` в PostgreSQL). На SQLite разницы нет и дрейф
не детектируется. Перевод существующих колонок в `timestamptz` требует
конвертации значений (`AT TIME ZONE`) и потенциально меняет данные
(`CURRENT_TIMESTAMP` в PostgreSQL пишется в локальной зоне сервера), поэтому
он вынесен в отдельную задачу и **не** выполняется этой миграцией.

## 7. Как проверить

```powershell
# применить цепочку к пустой БД и убедиться, что модели совпадают
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m pytest tests/test_schema_alignment.py -v

# полный набор тестов
.venv\Scripts\python.exe -m pytest
```

`compare_metadata()` — это тот же механизм, что использует
`alembic revision --autogenerate`; пустой результат означает, что следующая
автогенерируемая миграция не будет содержать «фантомных» изменений.

## 8. Существующие dev-БД, созданные через `create_all()`

`Base.metadata.create_all()` не изменяет уже существующие таблицы. Поэтому
`bot.db`, созданный до появления миграций 2–5, отстаёт от моделей на **все**
изменения цепочки: проверка на копии локального `bot.db` показала отсутствие
`orders.currency`, `orders.tracking_number` и `order_items.created_at` при
наличии «мёртвых» колонок `users.phone`,
`document_types.description_uk/description_ru/target_chat_id`.

Попытка «починить» такую БД через `alembic stamp <revision>` + `upgrade head`
не помогает: revision-ы 2–4 считаются применёнными, хотя их колонок нет
(ORM падает на `table orders has no column named currency`). Защитные проверки
в `c4f1a9d7b2e3` нужны только для идемпотентности, а не для ремонта.

Поэтому единственный надёжный путь — пересоздать локальную БД из цепочки
миграций (данные dev-БД не являются продакшен-данными):

```powershell
# при необходимости сначала сохраните копию файла
Copy-Item bot.db bot.db.bak
Remove-Item bot.db
.venv\Scripts\python.exe -m alembic upgrade head
```

Автоматическая инициализация приложения на БД, созданной Alembic, — отдельная
задача (issue #7).

