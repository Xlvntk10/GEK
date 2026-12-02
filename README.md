# Информационная система: Academy AI — платформа подготовки к IELTS

**Курс:** Прикладное программное обеспечение информационных систем (2026 г.)
**Автор:** Студент группы [Номер группы] — [ФИО]

## 1. Описание предметной области

Academy AI автоматизирует самостоятельную подготовку к экзамену IELTS и изучение английского (A2–B2) и основ Python. Пользователь — студент, который готовится к IELTS. Система хранит каталог навыков, уроков и упражнений, проверяет ответы на сервере и начисляет опыт, ведёт IELTS Studio (черновики Writing/Speaking, тесты Reading/Listening), недельный план занятий и статистику. Для лабораторных работ добавлен модуль **«Личный словарь IELTS»**: пользователь добавляет, ищет, фильтрует, редактирует и удаляет слова, отмечает выученные. Мобильное приложение на Flutter работает с тем же API, с входом по email и паролю.

## 2. Архитектура данных (ER-диаграмма)

![Схема базы данных](docs/er_diagram.png)

Исходная схема ЛР 1–2 (`app/database/models.py`, база `database.db`):

* Таблица `Skill` — навык IELTS (Listening, Reading, Writing, Speaking). Связь «один-ко-многим» с `Lesson`.
* Таблица `Lesson` — урок с уровнем CEFR, внешний ключ `skill_id`. Связь «один-ко-многим» с `Exercise`.
* Таблица `Exercise` — упражнение с правильным ответом и баллами, внешний ключ `lesson_id`. Связь «один-ко-многим» с `Attempt`.
* Таблица `Attempt` — попытка ответа: ответ, верно/неверно, полученные баллы, внешний ключ `exercise_id`.

Расширение для ЛР 3–5 и 10 (отдельная база `lab.db`, те же `models.py`):

```mermaid
erDiagram
    AppUser ||--o{ AuthToken : "выдаёт"
    AppUser ||--o{ StudyWord : "владеет"
    AppUser {
        int id PK
        string email UK
        string name
        string password_hash "scrypt + соль"
        datetime created_at
    }
    AuthToken {
        string token_hash PK "SHA-256, сам токен не хранится"
        int user_id FK
        datetime expires_at
    }
    StudyWord {
        int id PK
        int owner_id FK "NULL = общий демо-словарь"
        string term
        string translation
        string example
        string skill "listening|reading|writing|speaking"
        string level "A1..C2"
        int difficulty "1..5"
        bool is_learned
        datetime created_at
        datetime updated_at
    }
```

* `AppUser` — пользователь мобильного приложения. «Один-ко-многим» с `AuthToken` и `StudyWord` (каскадное удаление).
* `AuthToken` — выданный токен входа; при выходе строка удаляется, токен перестаёт работать.
* `StudyWord` — слово личного словаря, уникально в паре (`owner_id`, `term`).

Остальные таблицы основной базы (планировщик, IELTS Studio, повторение слов, офлайн-квитанции) управляются миграциями Alembic `migrations/versions/0001…0009`.

## 3. Технологический стек

* **Backend:** Python 3.13, FastAPI, Uvicorn, Pydantic v2
* **Database / ORM:** SQLite (локально и в Docker) / PostgreSQL (облако), SQLModel (SQLAlchemy 2), Alembic
* **Frontend UI:** Streamlit, Requests (ЛР 5); основной веб-клиент — React + TypeScript + Vite (PWA)
* **Mobile:** Flutter 3.50 / Dart 3.14, http, flutter_secure_storage, shared_preferences (ЛР 9–11)
* **DevOps / Инфраструктура:** Docker, Docker Compose, Git
* **Тесты:** pytest + TestClient (httpx), flutter_test, integration_test
* **AI-tools (вспомогательные инструменты):** Cursor IDE / Claude Code (генерация шаблонов, ревью кода и тестовых сценариев).

## 4. Инструкция по локальному развертыванию

Проект полностью контейнеризирован. Для его запуска на любом компьютере не требуется отдельно устанавливать Python или СУБД.

### Предварительные требования:
На вашем компьютере должен быть установлен **Docker Desktop** (включающий Docker Compose).

### Шаги для запуска:
1. Клонируйте репозиторий:
   ```bash
   git clone https://github.com/[ваш_логин]/[имя_репозитория].git
   cd [имя_репозитория]
   ```
2. Запустите сборку и оркестрацию контейнеров:
   ```bash
   docker-compose up --build
   ```
3. После успешного запуска сервисы будут доступны по адресам:
   * **Пользовательский интерфейс (Frontend):** http://localhost:8501
   * **Документация API (Swagger UI):** http://localhost:8000/docs

При первом старте контейнер бэкенда создаёт базу (миграции Alembic: 40 уроков, 9 тестов IELTS) и 5 демо-слов в словаре. Данные лежат в томе `academy-data` и сохраняются после `docker-compose down`. Полный сброс: `docker-compose down -v`.

### Запуск без Docker (Windows, PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m scripts.prepare_db      # миграции database.db с резервной копией
.\.venv\Scripts\python seed.py                    # демо-данные ЛР 2 и демо-слова
.\.venv\Scripts\python -m uvicorn app.main:app --reload    # терминал 1 → http://127.0.0.1:8000/docs
.\.venv\Scripts\streamlit run app/frontend/ui.py           # терминал 2 → http://localhost:8501
```

### Мобильное приложение (ЛР 10–11)

```powershell
.\.venv\Scripts\python -m scripts.mobile_lab_server --port 8027     # изолированный API для эмулятора
powershell -File scripts\mobile.ps1 -Action run -ApiBaseUrl http://10.0.2.2:8027
```

Подробности: [mobile/README.md](mobile/README.md), [docs/LAB_10.md](docs/LAB_10.md).

## 5. Запуск тестов

Для проверки работоспособности внутренних механизмов и API выполните команду (локально в виртуальном окружении):
```bash
pytest
```

* `tests/test_api.py` — 24 интеграционных теста REST API словаря и мобильной авторизации (GET/POST/PATCH/DELETE, 404/409/422/401/429, фильтры, SQL-инъекция).
* Остальные файлы `tests/` — регрессия уроков, IELTS, планировщика, офлайн-синхронизации, аккаунтов и миграций.
* Flutter: `powershell -File scripts\mobile.ps1 -Action analyze` и `-Action test`; сквозной тест на эмуляторе — `-Action integration`.

## 6. REST API модуля «Личный словарь»

| Метод | Путь | Назначение | Коды |
|---|---|---|---|
| GET | `/api/words` | список; `search`, `skill`, `level`, `is_learned`, `min_difficulty`, `max_difficulty`, `sort_by`, `order`, `limit`, `offset` | 200, 422 |
| GET | `/api/words/{id}` | одно слово | 200, 404 |
| POST | `/api/words` | создать | 201, 409, 422 |
| PATCH | `/api/words/{id}` | частичное обновление (`sqlmodel_update`) | 200, 404, 409, 422 |
| DELETE | `/api/words/{id}` | удалить с проверкой существования | 200, 404 |
| POST | `/api/mobile/auth/register` | регистрация, выдаёт токен | 201, 409, 422 |
| POST | `/api/mobile/auth/login` | вход | 200, 401, 429 |
| GET | `/api/mobile/auth/me` | текущий пользователь | 200, 401 |
| POST | `/api/mobile/auth/logout` | отзыв токена | 200, 401 |

Без заголовка `Authorization` словарь работает с общим демо-списком (Swagger, Streamlit). С `Authorization: Bearer <token>` — только со словами этого пользователя.

## 7. Структура репозитория

```
├── app/
│   ├── database/        db.py (engine, get_session, lab.db), models.py (ORM SQLModel)
│   ├── routers/         words.py (CRUD), mobile_auth.py, exercises.py, ielts.py, planner.py, …
│   ├── services/        бизнес-логика (обучение, IELTS, планировщик, mobile_auth)
│   ├── frontend/ui.py   интерфейс Streamlit
│   └── main.py          точка входа FastAPI
├── tests/               test_api.py и регрессионные тесты
├── mobile/              Flutter-приложение (lib/screens, widgets, models, services, repositories, providers, utils, theme; test; integration_test)
├── frontend/            основной веб-клиент React (PWA)
├── migrations/          Alembic
├── docs/                LAB_09–11, PROJECT_CHECKLIST, DEFENSE, lab9–11, reports/ (история версий)
├── Dockerfile, Dockerfile.frontend, docker-compose.yml, .dockerignore, .gitignore
└── requirements.txt, requirements-frontend.txt, requirements-cloud.txt
```

## 8. Документация к защите

* [docs/PROJECT_CHECKLIST.md](docs/PROJECT_CHECKLIST.md) — все критерии ЛР 1–11: статус, файл, как проверить, что показать.
* [docs/LAB_09.md](docs/LAB_09.md), [docs/LAB_10.md](docs/LAB_10.md), [docs/LAB_11.md](docs/LAB_11.md) — отчёты по мобильной части.
* [docs/DEFENSE.md](docs/DEFENSE.md) — сценарий защиты на 5–7 минут (на казахском).
* [docs/reports/](docs/reports/) — история разработки (V2–V6, облако, Magic Link). Прежний подробный README: [docs/reports/README_V6_FULL.md](docs/reports/README_V6_FULL.md).
