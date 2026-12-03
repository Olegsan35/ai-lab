\# Лабораторная работа №1:



Выполнил: Петров Денис Львович, группа М3О-419Б-23



Выполнено на 4



\## Что сделано

\- \*\*Агент:\*\* opencode с бесплатными моделями.

\- \*\*MCP:\*\* подключён сервер Context7 для актуальной документации библиотек (`opencode.json`).

\- \*\*Skill:\*\* свой навык `django-docker-check` — проверка, что приложение собирается,

&#x20; мигрирует и проходит тесты (`.opencode/skills/django-docker-check/SKILL.md`).

\- \*\*AGENTS.md:\*\* правила проекта для агента (стек, команды, ограничения).

\- \*\*Веб-приложение\*\* для подготовки к экзамену (тесты с вариантами ответов),

&#x20; написанное агентом методом вайб-кодинга — папка `vibe/`.

&#x20; Django 5 + PostgreSQL 16, запуск в Docker Compose, 18 тестов.

\- Заметки о разработке и ревью — `docs/vibe-notes.md`, скриншоты — `docs/screenshots/`.



\## Требования

\- Windows 11

\- Docker Desktop

\- opencode (для работы с агентом)



\## Запуск приложения

&#x20;   cd vibe

&#x20;   copy .env.example .env

&#x20;   docker compose up -d --build

&#x20;   docker compose exec web python manage.py createsuperuser



Сайт: http://localhost:8000, админка: http://localhost:8000/admin



Тесты:



&#x20;   docker compose exec web python manage.py test



Остановка:



&#x20;   docker compose down



\## Структура

&#x20;   lab1/

&#x20;   ├── AGENTS.md               правила для агента

&#x20;   ├── opencode.json           подключение MCP Context7

&#x20;   ├── .opencode/skills/       свой навык

&#x20;   ├── vibe/                   приложение (Django + PostgreSQL + Docker)

&#x20;   └── docs/                   заметки и скриншоты

