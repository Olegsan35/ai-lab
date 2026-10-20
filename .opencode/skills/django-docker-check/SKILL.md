---
name: django-docker-check
description: Проверка, что Django-приложение в Docker Compose собирается, мигрирует и проходит тесты. Использовать после любых изменений кода перед коммитом.
---

# Проверка Django-приложения в Docker

Выполни по порядку. При ошибке — остановись, покажи лог и предложи исправление:

1. `docker compose up -d --build`
2. `docker compose ps` — все сервисы должны быть в статусе running/healthy
3. `docker compose exec web python manage.py check`
4. `docker compose exec web python manage.py makemigrations --check --dry-run` — не должно быть несозданных миграций
5. `docker compose exec web python manage.py migrate`
6. `docker compose exec web python manage.py test`
7. Попроси пользователя открыть http://localhost:8000 в браузере

В конце выведи краткий отчёт: что прошло ✅, что упало ❌.
