# IMS - Industrial Equipment Monitoring System

## Назначение

Backend MVP для мониторинга промышленного оборудования:

- регистрация оборудования и датчиков;
- JWT-авторизация и RBAC;
- асинхронная эмуляция показаний;
- история телеметрии;
- автоматическое обнаружение отклонений;
- уведомления и журналы событий;
- обновления через WebSocket.

## Технологии

- Python 3.13+
- FastAPI
- SQLAlchemy 2 async
- PostgreSQL 16
- Alembic
- Pydantic 2
- Argon2id
- JWT
- Docker Compose

## Быстрый запуск

```powershell
docker compose up --build
```

После запуска:

- API: `http://localhost:8000`
- Swagger: `http://localhost:8000/docs`
- Проверка доступности: `GET http://localhost:8000/health`
- PostgreSQL: `localhost:5432`

Docker-образ сначала применяет `alembic upgrade head`, затем запускает Uvicorn. При старте приложение также создаёт роли и начального администратора.

Стартовый пользователь задаётся переменными Compose:

- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`

Секреты (`DATABASE_URL`, `JWT_SECRET`, `ADMIN_PASSWORD`) не имеют значений
по умолчанию: приложение не запустится, если они не заданы в окружении или
`.env`. В репозитории хранится только шаблон `.env.example` с плейсхолдерами.
В продакшене обязательно замените пароль администратора и `JWT_SECRET`
на случайные значения.

## Локальный запуск

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn main:app --host 0.0.0.0 --port 8000
```

Скопируйте `.env.example` в `.env` и заполните обязательные переменные:

- `DATABASE_URL` — строка подключения к PostgreSQL с async-драйвером;
- `JWT_SECRET` — длинная случайная строка для подписи токенов;
- `ADMIN_PASSWORD` — пароль начального администратора.

Пример `DATABASE_URL`:

```text
postgresql+asyncpg://ims:ims@localhost:5432/ims
```

Файл `.env` не коммитится в Git.

## Структура

- `main.py` — создание FastAPI-приложения.
- `core/` — настройки, JWT и RBAC.
- `db/` — асинхронный engine и сессии SQLAlchemy.
- `models/` — таблицы и связи.
- `schemas/` — Pydantic-модели.
- `routers/` — REST API.
- `services/` — авторизация, телеметрия, alerts и журналирование.
- `emulator/` — асинхронная генерация показаний.
- `websocket/` — рассылка событий.
- `alembic/` — миграции базы.

## Авторизация

Вход:

```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "change-me"
}
```

Ответ:

```json
{
  "access_token": "<JWT>",
  "token_type": "bearer"
}
```

Передавайте токен в заголовке:

```http
Authorization: Bearer <JWT>
```

Проверка пользователя:

```http
GET /api/auth/me
```

## Роли

- `Operator` — просмотр, подтверждение уведомлений и журнал событий.
- `Engineer` — оборудование, датчики, эмуляция и закрытие уведомлений.
- `Admin` — полный доступ и управление пользователями.

Все права проверяются на backend.

## Основные маршруты

### Оборудование

- `GET /api/equipment`
- `GET /api/equipment/{id}`
- `POST /api/equipment`
- `PATCH /api/equipment/{id}`
- `DELETE /api/equipment/{id}`

При удалении администратором запись архивируется через `status=false`; исторические данные сохраняются.

### Датчики

- `GET /api/sensors`
- `GET /api/sensors/{id}`
- `GET /api/equipment/{equipment_id}/sensors`
- `POST /api/sensors`
- `PATCH /api/sensors/{sensor_id}`
- `POST /api/sensors/{sensor_id}/start`
- `POST /api/sensors/{sensor_id}/stop`

Датчик содержит тип параметра, единицу, диапазон, пороги и интервал генерации.

### Телеметрия

- `POST /api/telemetry`
- `GET /api/telemetry`
- `GET /api/sensors/{sensor_id}/telemetry`
- `GET /api/dashboard/telemetry/15m`

Пример создания показания:

```json
{
  "sensor_id": 1,
  "value": "42.500"
}
```

Качество значения:

- `good` — в нормальном диапазоне;
- `warning` — достигнут порог предупреждения;
- `bad` — достигнут критический порог;
- `invalid` — значение выходит за диапазон датчика.

### Уведомления

- `GET /api/alerts`
- `GET /api/alerts/{id}`
- `POST /api/alerts/{id}/acknowledge`
- `POST /api/alerts/{id}/resolve`

Переходы статусов:

```text
Firing -> Acknowledged -> Resolved
```

Закрыть можно только подтверждённое уведомление.

### Пользователи и журнал

- `GET /api/users`
- `POST /api/users`
- `PATCH /api/users/{id}`
- `GET /api/events`

Эти маршруты защищены ролями, а журнал поддерживает фильтрацию и пагинацию.

## Эмуляция

Запуск создаёт сессию эмуляции и асинхронную задачу. Показания генерируются с интервалом `sampling_interval` в секундах.

Повторный запуск активного датчика запрещён. Остановка отменяет задачу и сохраняет время остановки.

## WebSocket

Подключение:

```text
ws://localhost:8000/ws/telemetry
```

Токен передаётся не в query-параметре, а в заголовке `Sec-WebSocket-Protocol`
в виде подпротоколов `bearer, <JWT>` (иначе он светился бы в логах прокси):

```ts
new WebSocket("ws://localhost:8000/ws/telemetry", ["bearer", token]);
```

События:

- `telemetry.updated`
- `alert.created`
- `alert.updated`

Пример события:

```json
{
  "type": "telemetry.updated",
  "data": {
    "sensor_id": 1,
    "value": 42.5,
    "quality": "good",
    "measured_at": "2026-12-22T12:00:00Z"
  }
}
```

## Dashboard

`GET /api/dashboard` возвращает количество оборудования в норме, с предупреждениями и авариями, неактивное оборудование, последние показания, число активных уведомлений и статус WebSocket.
