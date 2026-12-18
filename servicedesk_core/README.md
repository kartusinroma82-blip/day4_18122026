# ServiceDesk Core

Модульная система управления заявками ИТ-поддержки (модульный монолит) на **Python 3.11+ / FastAPI / SQLAlchemy 2.0 (async) / Pydantic v2 / PostgreSQL / SQLite**.

## Структура

```
servicedesk_core/
├── app/
│   ├── core/                  # Ядро: конфигурация, БД, базовые классы, шина событий
│   │   ├── config.py          #   Настройки из .env (pydantic-settings)
│   │   ├── database.py        #   AsyncEngine, AsyncSession, Base
│   │   ├── event_bus.py       #   EventBus + доменные события
│   │   ├── security.py        #   Пароли (PBKDF2) и JWT
│   │   └── utils.py
│   ├── modules/
│   │   ├── users/             # Пользователи и авторизация
│   │   ├── tickets/           # Управление заявками
│   │   ├── sla/               # Контроль сроков (SLA)
│   │   └── notifications/     # Уведомления
│   └── main.py                # Точка входа, роутеры, обработчики ошибок
├── tests/                     # Модульные и интеграционные тесты (pytest)
├── requirements.txt
└── .env.example
```

Внутри каждого модуля единая слоистая структура: `models.py`, `schemas.py`, `repository.py`, `service.py`, `router.py`.

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # при желании поправьте настройки
uvicorn app.main:app --reload
```

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Тесты

```bash
pytest
```

## Эндпоинты

| Метод | Путь | Доступ | Описание |
|---|---|---|---|
| POST | /auth/register | — | Регистрация (роль client) |
| POST | /auth/login | — | Выдача JWT |
| GET | /users/me | любой авторизованный | Текущий профиль |
| GET | /users | admin | Список пользователей |
| GET | /users/{id} | admin | Профиль по id |
| POST | /tickets | любой | Создание заявки |
| GET | /tickets | любой | Список: пагинация, фильтры по статусу/приоритету |
| GET | /tickets/{id} | любой | Карточка (клиент видит только свои) |
| PATCH | /tickets/{id}/status | agent, admin | Перевод по жизненному циклу |
| PATCH | /tickets/{id}/assign | agent, admin | Назначение исполнителя |
| POST | /tickets/{id}/comments | любой | Комментарий |
| GET | /tickets/{id}/comments | любой | Комментарии заявки |
| POST | /sla/check | agent, admin | Проверка просроченных SLA |
| GET | /notifications | любой | Свои уведомления (admin — все) |

## Архитектурные решения

- **Изоляция модулей.** Запрещён импорт чужих `models.py` и `repository.py`. Модули общаются через публичные `service.py`, контракты `schemas.py` и события шины. Приоритеты/статусы/роли живут в `schemas.py` каждого модуля, чтобы соседние модули могли пользоваться enum'ами, не трогая ORM-модели.
- **EventBus.** Синхронная in-process шина с async-обработчиками. SLA подписан на `TicketCreatedEvent` (создание записи + расчёт дедлайна: high +2ч, medium +8ч, low +24ч), уведомления — на `TicketStatusChangedEvent` и `SLABreachedEvent`.
- **Единый формат ошибок.** 403/404/422 возвращают `{"detail": ...}` (для 422 — ещё блок `errors`), формат задан обработчиками в `main.py`.
- **Проверка ролей.** Зависимость `require_role(*roles)` в `app/modules/users/dependencies.py`.
- **Пароли.** PBKDF2-HMAC-SHA256 (без внешних нативных зависимостей), JWT — библиотека PyJWT.

Администратора из коробки можно создать напрямую в БД (регистрация всегда даёт роль `client`).
