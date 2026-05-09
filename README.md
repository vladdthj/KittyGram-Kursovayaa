# Kittygram Recommendations API

Учебный backend Kittygram на Django REST Framework с пользовательским сценарием «Рекомендации котов».

## Возможности

- CRUD для котов.
- Справочник тегов характера/настроения.
- Профиль предпочтений пользователя.
- Персональная выдача рекомендаций с `score` и объяснениями.
- Фидбек по рекомендации: `like`, `dislike`, `hide`.
- История рекомендаций, фильтрация и пагинация.
- Обычный пользовательский интерфейс: витрина котов, личный кабинет, меню, формы котов и предпочтений.
- Разделение ролей: обычный пользователь попадает в кабинет и рекомендации, staff-пользователь — в единое управление.
- Единое окно администратора `/manage/` со статистикой, быстрыми действиями и модерацией.
- Быстрые API-действия: мои коты, популярные коты и статистика рекомендаций.
- Swagger/Redoc, Docker, `.env.example`, Postman-коллекция.

## Локальный запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Swagger: `http://127.0.0.1:8000/api/docs/`
Redoc: `http://127.0.0.1:8000/api/redoc/`
Пользовательское меню: `http://127.0.0.1:8000/`

## Docker

```bash
cp .env.example .env
docker compose up --build
docker compose exec backend python manage.py createsuperuser
```

Backend будет доступен на `http://127.0.0.1:8000/`.

## Основные эндпоинты

| URL | Метод | Назначение |
| --- | --- | --- |
| `/api/tags/` | GET | Список тегов |
| `/api/cats/` | GET/POST | Список и создание котов |
| `/api/cats/mine/` | GET | Коты текущего пользователя |
| `/api/cats/popular/` | GET | Коты, чаще попадавшие в рекомендации |
| `/api/cats/{id}/` | GET/PATCH/DELETE | Детализация кота |
| `/api/preferences/me/` | GET/PUT/PATCH | Предпочтения текущего пользователя |
| `/api/recommendations/?limit=5&min_score=0.5` | GET | Получить рекомендации |
| `/api/recommendations/stats/` | GET | Статистика рекомендаций пользователя |
| `/api/recommendations/feedback/` | POST | Оставить фидбек |
| `/api/recommendations/history/` | GET | История рекомендаций |
| `/api/recommendations/history/{id}/` | GET | Детализация записи истории |
| `/api/recommendations/history/clear/` | DELETE | Очистить историю |

## Примеры запросов

Обновить предпочтения:

```json
{
  "preferred_tag_ids": [1, 2],
  "min_age_months": 6,
  "max_age_months": 48,
  "sex": "female",
  "breed": "Сибирская",
  "is_active": true
}
```

Успешный ответ рекомендаций:

```json
{
  "count": 1,
  "results": [
    {
      "id": 12,
      "cat": {"id": 5, "name": "Муся"},
      "score": "0.850",
      "reasons": ["Совпали теги: calm", "Совпал пол"],
      "feedback_type": null,
      "created_at": "2026-05-07T18:00:00Z"
    }
  ]
}
```

Фидбек:

```json
{
  "log": 12,
  "feedback_type": "like",
  "comment": "Подходит по характеру"
}
```

Ошибка валидации:

```json
{
  "max_age_months": ["Максимальный возраст не может быть меньше минимального."]
}
```

## Проверка

```bash
python manage.py test
```

Postman-коллекция лежит в `postman/Kittygram Recommendations.postman_collection.json`.

## Пользовательские страницы

- `/cats/` — общая витрина с фильтрами.
- `/dashboard/` — личный кабинет.
- `/cats/my/` и `/cats/new/` — управление своими котами.
- `/preferences/` — форма предпочтений.
- `/recommendations/` и `/recommendations/history/` — подборка и история.
- `/manage/` — единый экран администратора для staff-пользователей.
- `/accounts/signup/` — регистрация обычного пользователя.
