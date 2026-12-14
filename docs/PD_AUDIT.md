# 🔒 PD Audit — полнотекстовый поиск персональных данных

Автогенерировано скриптом `scripts/pd_audit_search.py` (Эпик 1, задача 1.1).

Просканировано файлов: **107**.

Ключевые слова: passport, passport_number, inn, snils, address,
registration, date_of_birth, place_of_birth, паспорт, инн, снилс,
адрес, регистрация, дата рождения.

## `configs/base.yaml`

### Ключевое слово: `адрес` (1 совпадений)

- L38: `usdt: "₿ USDT (TRC20): TXYZ... (адрес кошелька)"`

## `data/business_config_demo.py`

### Ключевое слово: `адрес` (1 совпадений)

- L181: `"usdt": "₿ USDT (TRC20): TXYZ... (адрес кошелька)",`

## `db/crud.py`

### Ключевое слово: `address` (1 совпадений)

- L243: `delivery_paczkomat=delivery.get("address") if delivery else None,`

## `docs/BUSINESS_CONFIG_GUIDE.md`

### Ключевое слово: `address` (1 совпадений)

- L71: `| `email` | Email address | — |`

## `docs/cleanup_illegal_services.md`

### Ключевое слово: `address` (2 совпадений)

- L81: `> Telegram-аккаунте), «адрес доставки» (`delivery_paczkomat`/`delivery.get("address")`)`
- L82: `> и «IP address» в тестах коннективности **не являются** персональными данными`

### Ключевое слово: `date_of_birth` (1 совпадений)

- L64: ``date_of_birth`) из таблиц `orders`, `users`, `document_types`, если они существуют.`

### Ключевое слово: `inn` (1 совпадений)

- L63: `удаляет legacy-колонки (`passport_number`, `inn`, `snils`, `registration_address`,`

### Ключевое слово: `passport` (1 совпадений)

- L38: `- **`config_runtime.py`** — комментарий про `ROUTING_VISA/PASSPORT` заменён на постерный.`

### Ключевое слово: `passport_number` (1 совпадений)

- L63: `удаляет legacy-колонки (`passport_number`, `inn`, `snils`, `registration_address`,`

### Ключевое слово: `snils` (1 совпадений)

- L63: `удаляет legacy-колонки (`passport_number`, `inn`, `snils`, `registration_address`,`

### Ключевое слово: `адрес` (1 совпадений)

- L81: `> Telegram-аккаунте), «адрес доставки» (`delivery_paczkomat`/`delivery.get("address")`)`

### Ключевое слово: `адреса` (2 совпадений)

- L8: `удостоверяющие личность, идентификаторы, даты рождения, адреса регистрации и т.п.)`
- L16: `(документы, удостоверяющие личность, номера, даты рождения, адреса проживания,`

### Ключевое слово: `регистрации` (1 совпадений)

- L8: `удостоверяющие личность, идентификаторы, даты рождения, адреса регистрации и т.п.)`

### Ключевое слово: `регистрация` (1 совпадений)

- L80: `> **Замечание:** термины `RegistrationMiddleware` (регистрация *пользователя* в`

## `docs/DB_SCHEMA.md`

### Ключевое слово: `date_of_birth` (1 совпадений)

- L47: ``snils`, `registration_address`, `date_of_birth`) не возвращается —`

### Ключевое слово: `inn` (1 совпадений)

- L46: `Ни одно персональное поле из `a1b2c3d4e5f6` (`passport_number`, `inn`,`

### Ключевое слово: `passport_number` (1 совпадений)

- L46: `Ни одно персональное поле из `a1b2c3d4e5f6` (`passport_number`, `inn`,`

### Ключевое слово: `snils` (1 совпадений)

- L47: ``snils`, `registration_address`, `date_of_birth`) не возвращается —`

## `fsm/states.py`

### Ключевое слово: `адрес` (1 совпадений)

- L21: `5. filling_delivery — ввод данных для доставки (ФИО, телефон, адрес)`

## `handlers/order.py`

### Ключевое слово: `address` (1 совпадений)

- L627: `"address": truncate_for_storage(`

## `locales/en.json`

### Ключевое слово: `address` (2 совпадений)

- L9: `"delivery_prompt": "🚚 **Delivery**\n\nEnter delivery details in one message:\n\nFull name:\nPhone number:\nEmail:\nDelivery address or parcel locker number",`
- L10: `"delivery_format_error": "❌ Please enter details in the correct format:\n\nFull name:\nPhone number:\nEmail:\nDelivery address",`

## `migrations/versions/a1b2c3d4e5f6_remove_personal_data_fields.py`

### Ключевое слово: `date_of_birth` (3 совпадений)

- L34: `"date_of_birth",`
- L41: `"date_of_birth",`
- L48: `"date_of_birth",`

### Ключевое слово: `inn` (3 совпадений)

- L31: `"inn",`
- L38: `"inn",`
- L45: `"inn",`

### Ключевое слово: `passport_number` (3 совпадений)

- L30: `"passport_number",`
- L37: `"passport_number",`
- L44: `"passport_number",`

### Ключевое слово: `snils` (3 совпадений)

- L32: `"snils",`
- L39: `"snils",`
- L46: `"snils",`

## `README.md`

### Ключевое слово: `address` (1 совпадений)

- L27: `- 🚚 **Delivery / pickup** — enter courier address or choose self-pickup`

### Ключевое слово: `registration` (1 совпадений)

- L78: `│   ├── middleware.py         # Logging / user registration middleware`

## `scripts/pd_audit_search.py`

### Ключевое слово: `address` (2 совпадений)

- L31: `r"address|registration)\b",`
- L114: `"Ключевые слова: passport, passport_number, inn, snils, address,",`

### Ключевое слово: `date_of_birth` (2 совпадений)

- L30: `r"\b(passport_number|passport|snils|date_of_birth|place_of_birth|inn|"`
- L115: `"registration, date_of_birth, place_of_birth, паспорт, инн, снилс,",`

### Ключевое слово: `inn` (3 совпадений)

- L22: `# "running" matching "inn").`
- L30: `r"\b(passport_number|passport|snils|date_of_birth|place_of_birth|inn|"`
- L114: `"Ключевые слова: passport, passport_number, inn, snils, address,",`

### Ключевое слово: `passport` (2 совпадений)

- L30: `r"\b(passport_number|passport|snils|date_of_birth|place_of_birth|inn|"`
- L114: `"Ключевые слова: passport, passport_number, inn, snils, address,",`

### Ключевое слово: `passport_number` (2 совпадений)

- L30: `r"\b(passport_number|passport|snils|date_of_birth|place_of_birth|inn|"`
- L114: `"Ключевые слова: passport, passport_number, inn, snils, address,",`

### Ключевое слово: `place_of_birth` (2 совпадений)

- L30: `r"\b(passport_number|passport|snils|date_of_birth|place_of_birth|inn|"`
- L115: `"registration, date_of_birth, place_of_birth, паспорт, инн, снилс,",`

### Ключевое слово: `registration` (2 совпадений)

- L31: `r"address|registration)\b",`
- L115: `"registration, date_of_birth, place_of_birth, паспорт, инн, снилс,",`

### Ключевое слово: `snils` (2 совпадений)

- L30: `r"\b(passport_number|passport|snils|date_of_birth|place_of_birth|inn|"`
- L114: `"Ключевые слова: passport, passport_number, inn, snils, address,",`

### Ключевое слово: `адрес` (2 совпадений)

- L35: `r"\b(паспорт\w*|инн\b|снилс\w*|адрес\w*|регистраци\w*|дата\s+рождения)\b",`
- L116: `"адрес, регистрация, дата рождения.",`

### Ключевое слово: `дата рождения` (1 совпадений)

- L116: `"адрес, регистрация, дата рождения.",`

### Ключевое слово: `инн` (2 совпадений)

- L35: `r"\b(паспорт\w*|инн\b|снилс\w*|адрес\w*|регистраци\w*|дата\s+рождения)\b",`
- L115: `"registration, date_of_birth, place_of_birth, паспорт, инн, снилс,",`

### Ключевое слово: `паспорт` (2 совпадений)

- L35: `r"\b(паспорт\w*|инн\b|снилс\w*|адрес\w*|регистраци\w*|дата\s+рождения)\b",`
- L115: `"registration, date_of_birth, place_of_birth, паспорт, инн, снилс,",`

### Ключевое слово: `регистраци` (1 совпадений)

- L35: `r"\b(паспорт\w*|инн\b|снилс\w*|адрес\w*|регистраци\w*|дата\s+рождения)\b",`

### Ключевое слово: `регистрация` (1 совпадений)

- L116: `"адрес, регистрация, дата рождения.",`

### Ключевое слово: `снилс` (2 совпадений)

- L35: `r"\b(паспорт\w*|инн\b|снилс\w*|адрес\w*|регистраци\w*|дата\s+рождения)\b",`
- L115: `"registration, date_of_birth, place_of_birth, паспорт, инн, снилс,",`

## `services/order_builder.py`

### Ключевое слово: `address` (2 совпадений)

- L54: `text += f"  Address: {delivery.get('address', '-')}\n\n"`
- L54: `text += f"  Address: {delivery.get('address', '-')}\n\n"`

## `tests/conftest.py`

### Ключевое слово: `address` (1 совпадений)

- L79: `# Try connecting to the first resolved address`

## `tests/test_crud.py`

### Ключевое слово: `address` (1 совпадений)

- L129: `"address": "Test St 1",`

## `tests/test_order_coverage.py`

### Ключевое слово: `address` (5 совпадений)

- L6: `- save_delivery (delivery address input)`
- L450: `"""Tests for delivery address input handler."""`
- L502: `assert session["delivery"]["address"] == "Main Street 1, Warsaw"`
- L531: `"""Verify missing address line defaults to '-'."""`
- L543: `assert session["delivery"]["address"] == "-"`

## `tests/test_schema_alignment.py`

### Ключевое слово: `date_of_birth` (1 совпадений)

- L45: `"date_of_birth",`

### Ключевое слово: `inn` (1 совпадений)

- L42: `"inn",`

### Ключевое слово: `passport_number` (1 совпадений)

- L41: `"passport_number",`

### Ключевое слово: `snils` (1 совпадений)

- L43: `"snils",`

## `tests/test_security.py`

### Ключевое слово: `address` (3 совпадений)

- L155: `"address": "St (1)",`
- L234: `"address": truncate_for_storage(raw_lines[3]),`
- L241: `assert delivery["address"] == "St (1), Apt#2"`

## `tests/test_telegram_connectivity.py`

### Ключевое слово: `address` (1 совпадений)

- L54: `"""Verify that ``api.telegram.org`` resolves to at least one IP address.`

## `utils/middleware.py`

### Ключевое слово: `регистрации` (2 совпадений)

- L24: `Middleware для автоматической регистрации пользователей.`
- L30: `Позволяет избежать дублирования кода регистрации в каждом хендлере`

### Ключевое слово: `регистрация` (1 совпадений)

- L5: `- RegistrationMiddleware: автоматическая регистрация пользователей`

## `utils/router.py`

### Ключевое слово: `address` (2 совпадений)

- L195: `text += f"  Address: {_escape_markdown(delivery.get('address', '-'))}\n\n"`
- L195: `text += f"  Address: {_escape_markdown(delivery.get('address', '-'))}\n\n"`

## 📊 Итоговая статистика

- Файлов с совпадениями: **21**
- Всего совпадений: **88**
