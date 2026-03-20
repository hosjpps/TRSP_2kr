# Контрольная работа №2 — ТРСП

Приложение на FastAPI, реализующее работу с пользователями, товарами, cookie-аутентификацией и HTTP-заголовками.

## Структура проекта

```
├── app.py              # Основное приложение FastAPI (маршруты, логика)
├── models.py           # Pydantic-модели (UserCreate, LoginData, CommonHeaders)
├── requirements.txt    # Зависимости
└── templates/
    └── index.html      # Веб-интерфейс для тестирования API
```

## Установка и запуск

```bash
# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка зависимостей
pip install -r requirements.txt

# Запуск сервера
python3 app.py
```

После запуска:
- Веб-интерфейс: http://127.0.0.1:8000
- Swagger UI: http://127.0.0.1:8000/docs

## Реализованные задания

### Задание 3.1 — Создание пользователя

`POST /create_user` — принимает JSON с данными пользователя. Валидация через Pydantic-модель `UserCreate`:
- `name` (str) — обязательное
- `email` (EmailStr) — обязательное, проверка формата
- `age` (int) — необязательное, должно быть положительным
- `is_subscribed` (bool) — необязательное

### Задание 3.2 — Работа с товарами

- `GET /product/{product_id}` — получение товара по ID. Возвращает 404, если товар не найден.
- `GET /products/search?keyword=...&category=...&limit=...` — поиск товаров по ключевому слову с фильтрацией по категории и ограничением количества результатов.

Маршруты разнесены (`/product/` и `/products/`), чтобы избежать конфликтов при обработке FastAPI.

### Задание 5.1 — Cookie-аутентификация

- `POST /login` — вход по логину и паролю, установка httponly cookie `session_token`
- `GET /user` — защищённый маршрут, проверяет наличие и валидность cookie
- Без cookie или с невалидным → 401 `{"message": "Unauthorized"}`

### Задание 5.2 — Подписанные cookie

Cookie `session_token` содержит подписанное значение в формате `<user_id>.<signature>`, где:
- `user_id` — UUID v4
- `signature` — криптографическая подпись через библиотеку `itsdangerous`

`GET /profile` — проверяет подпись, при подделке возвращает 401 `{"message": "Invalid session"}`.

### Задание 5.3 — Динамическое время жизни сессии

Расширение задания 5.2. Формат cookie: `<user_id>.<timestamp>.<signature>`.

Логика продления:
- Запрос менее чем через 3 минуты после последней активности → cookie **не обновляется**
- Запрос через 3–5 минут → сессия **продлевается** (cookie обновляется с новым timestamp)
- Запрос через 5+ минут → сессия **истекла**, 401 `{"message": "Session expired"}`

Любая подделка данных в cookie (user_id, timestamp, подпись) блокируется.

### Задание 5.4 — Заголовки запроса

`GET /headers` — извлекает заголовки `User-Agent` и `Accept-Language` из запроса. Возвращает 400, если заголовки отсутствуют или `Accept-Language` имеет неверный формат.

### Задание 5.5 — Модель CommonHeaders (DRY)

Pydantic-модель `CommonHeaders` для переиспользования извлечения заголовков в нескольких маршрутах:
- `GET /headers` — возвращает заголовки
- `GET /info` — возвращает заголовки + сообщение, а также HTTP-заголовок `X-Server-Time` с текущим серверным временем

## Эндпоинты

| Метод | Маршрут | Задание | Описание |
|-------|---------|---------|----------|
| POST | `/create_user` | 3.1 | Создание пользователя |
| GET | `/product/{product_id}` | 3.2 | Товар по ID |
| GET | `/products/search` | 3.2 | Поиск товаров |
| POST | `/login` | 5.1–5.3 | Вход в систему |
| GET | `/user` | 5.1 | Профиль (простая проверка) |
| GET | `/profile` | 5.2–5.3 | Профиль (подпись + сессии) |
| POST | `/logout` | — | Выход из системы |
| GET | `/headers` | 5.4–5.5 | Заголовки запроса |
| GET | `/info` | 5.5 | Заголовки + серверное время |

## Тестирование

### Через веб-интерфейс

Откройте http://127.0.0.1:8000 — интерактивная панель с вкладками для каждого раздела.

### Через curl

```bash
# Создание пользователя
curl -X POST http://127.0.0.1:8000/create_user \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@example.com", "age": 30, "is_subscribed": true}'

# Получение товара
curl http://127.0.0.1:8000/product/123

# Поиск товаров
curl "http://127.0.0.1:8000/products/search?keyword=phone&category=Electronics&limit=5"

# Логин (сохраняет cookie)
curl -X POST http://127.0.0.1:8000/login \
  -H "Content-Type: application/json" \
  -d '{"username": "user123", "password": "password123"}' \
  -c cookies.txt

# Проверка профиля
curl http://127.0.0.1:8000/profile -b cookies.txt

# Заголовки
curl http://127.0.0.1:8000/headers \
  -H "Accept-Language: en-US,en;q=0.9,es;q=0.8"
```

### Тестовые аккаунты

| Логин | Пароль |
|-------|--------|
| `user123` | `password123` |
| `testuser` | `testpass` |

## Технологии

- Python 3
- FastAPI
- Pydantic v2
- itsdangerous (криптографическая подпись cookie)
- Jinja2 (шаблоны)
- Uvicorn (ASGI-сервер)
