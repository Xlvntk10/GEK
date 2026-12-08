# ARCHITECTURE — Academy AI

Academy AI — платформа подготовки к IELTS: уроки английского и Python, IELTS Studio, планировщик и модуль **«Личный словарь IELTS»**. Один backend на FastAPI обслуживает три клиента: мобильное приложение Flutter (ЛР 9–11), веб-клиент React PWA и учебный интерфейс Streamlit (ЛР 5).

![Архитектура](docs/diagrams/architecture.png)

Диаграмма строится скриптом `python -m scripts.draw_architecture` (файл `docs/diagrams/architecture.png`). Та же схема в Mermaid:

```mermaid
flowchart TB
  subgraph Clients[Клиенты]
    F[Flutter-приложение<br/>Android APK]
    R[React PWA<br/>frontend/]
    S[Streamlit UI<br/>app/frontend/ui.py]
  end
  subgraph Backend[Backend: FastAPI app/main.py]
    MW[Middleware: Origin/CSRF → 403,<br/>no-store, nosniff]
    V[Pydantic-схемы:<br/>422 — неверные значения,<br/>400 — битый JSON]
    RT[Роутеры: /api/words, /api/mobile/auth,<br/>/api/lessons, /api/ielts, /api/planner …]
    SV[Сервисы: learning, ielts, planner,<br/>mobile_auth]
  end
  AUTH[Модуль авторизации<br/>scrypt + соль, Bearer-токен,<br/>SHA-256 в БД, лимит попыток → 429]
  ORM[SQLModel / SQLAlchemy<br/>сессия на запрос, commit/rollback]
  DB1[(database.db<br/>Alembic 0001…0009)]
  DB2[(lab.db<br/>AppUser, AuthToken, StudyWord)]
  F -- HTTP JSON + Bearer --> MW
  R -- HTTP JSON + cookie --> MW
  S -- HTTP JSON --> MW
  MW --> V --> RT --> SV
  RT --> AUTH
  SV --> ORM
  AUTH --> ORM
  ORM --> DB1
  ORM --> DB2
```

## 1. Компоненты и взаимодействие

| Компонент | Технология | Где в коде | Ответственность |
|---|---|---|---|
| Мобильный клиент | Flutter 3.50 / Dart 3.14 | `mobile/lib` | вход/регистрация, дашборд, словарь (CRUD, поиск, фильтры, сортировка), уроки, IELTS Studio, профиль, офлайн-кеш |
| Веб-клиент | React 19 + TypeScript + Vite (PWA) | `frontend/src` | основной интерфейс обучения, офлайн-синхронизация |
| Учебный UI | Streamlit | `app/frontend/ui.py` | таблица и формы словаря (ЛР 5) |
| REST API | FastAPI, Pydantic v2, Uvicorn | `app/main.py`, `app/routers/*` | маршрутизация, валидация, коды ответа, заголовки безопасности |
| Авторизация и роли | `hashlib.scrypt`, `secrets`, SHA-256 | `app/services/mobile_auth.py`, `app/routers/mobile_auth.py` | регистрация, вход по логину или email, токены, выход, роли `user`/`admin`, блокировка, ограничение перебора, журнал событий с маской email |
| Панель администратора | FastAPI + React | `app/routers/admin.py`, `frontend/src/Admin.tsx` | статистика системы, управление пользователями (создание, роль, блокировка, удаление); только роль admin, иначе 403 |
| Расчёты обучения | Python | `app/services/learning_stats.py`, `analytics.py` | прогресс, проценты, правильные/неправильные ответы, успешность заданий (формулы — `CALCULATIONS.md`) |
| Бизнес-логика | Python | `app/services/*` | проверка ответов, XP, IELTS-оценки, план занятий |
| Доступ к данным | SQLModel / SQLAlchemy 2, Alembic | `app/database/db.py`, `models.py`, `migrations/` | сессии, транзакции, миграции |
| Базы данных | SQLite (локально, Docker), PostgreSQL (облако) | `database.db`, `lab.db` | хранение данных |
| CI/CD | GitHub Actions | `.github/workflows/ci.yml` | lint, безопасность, тесты, сборка APK и Docker |

**Поток запроса (пример — добавление слова с телефона).** Экран `WordFormScreen` → `WordsController.create()` (бизнес-логика; поля уже проверены `Validation`) → `WordsRepository.create()` → `ApiClient.post('/api/words')` с заголовком `Authorization: Bearer <token>` → middleware FastAPI → `optional_user` находит токен по SHA-256 в `authtoken` → `WordCreate` (Pydantic) проверяет поля → `save()` проверяет дубликат и делает `commit` (при ошибке — `rollback` и 409) → ответ 201 JSON → контроллер обновляет список и показывает SnackBar.

**Мобильное приложение — три уровня (ЛР 9):**

| Уровень | Папки | Примеры |
|---|---|---|
| Presentation | `lib/screens`, `lib/widgets`, `lib/theme` | `login_screen.dart`, `dashboard_screen.dart`, `words_screen.dart`, `word_form_screen.dart`, `profile_screen.dart` |
| Business Logic | `lib/providers`, `lib/utils` | `AuthController`, `WordsController`, `StudyController`, `Validation`, `filters.dart` |
| Data | `lib/repositories`, `lib/services`, `lib/models` | `WordsRepository`, `AuthRepository`, `ApiClient`, `SecureTokenStorage`, `CacheService`, `Word`, `AppUser` |

Экраны не обращаются к HTTP напрямую: только через контроллер → репозиторий. Новый раздел добавляется как экран + контроллер + репозиторий без изменения остальных.

## 2. Возможные ошибки компонентов (≥ 2 на компонент)

| Компонент | Возможная ошибка | Последствие | Защита в проекте | Чем проверено |
|---|---|---|---|---|
| Flutter-клиент | Нет сети / сервер недоступен | пустой экран, потеря ввода | `CacheService` показывает последнюю копию, плашка «Офлайн», изменения заблокированы | `repositories_test.dart`, `words_screen_test.dart`, TC11 |
| Flutter-клиент | Токен истёк или отозван (401) | бесконечные ошибки | `AuthController` удаляет токен из secure storage и открывает вход | `auth_flow_test.dart`, TC10 |
| Flutter-клиент | Невалидный ввод на маленьком экране не проверялся (BUG06) | 422 от сервера вместо подсказки | формы через `formPage`, все поля в дереве | `words_screen_test.dart` |
| React PWA | Устаревший service worker отдаёт старую сборку | пользователь видит старую версию | `PwaUpdate` с предложением обновиться | `PwaUpdate.test.tsx` |
| React PWA | Потеря ответов офлайн | несохранённый прогресс | очередь IndexedDB + `offline-sync` с идемпотентным `request_id` | `offline.test.tsx`, `test_offline.py` |
| API (FastAPI) | Битый JSON в теле запроса | раньше 422 вместо 400 | обработчик `malformed_json_is_400` → 400 | `test_it04`, `test_it05` |
| API (FastAPI) | Запрос с чужого сайта (CSRF) | действие от имени пользователя | middleware: проверка `Origin` и `X-Academy-Request` → 403 | `test_it13`, `test_local_study.py` |
| API (FastAPI) | Обращение к несуществующей/чужой записи | утечка данных | `get_word` → 404 для обоих случаев | `test_it07`, `test_it11`, `test_sec05` |
| Авторизация | Перебор паролей | взлом аккаунта | 5 неудач за 10 мин → 429 | `test_sec06` |
| Авторизация | Утечка базы или логов | раскрытие паролей/токенов | scrypt + соль; в БД только SHA-256 токена; в логах маска email | `test_sec01`, `test_sec04`, `test_sec08` |
| Авторизация | Обычный пользователь открывает панель администратора или назначает себе роль | захват системы | `required_admin` → 403; поле `role` при регистрации запрещено (422); роль меняет только админ | `test_ad03`, `test_ad05` |
| Авторизация | Администратор блокирует/понижает сам себя или последнего админа | потеря управления системой | проверка в `update_user`/`delete_user` → 409 | `test_ad09` |
| Авторизация | Небезопасный email (`<script>@x.kz`) принимался (BUG10) | XSS в клиентах, мусорные аккаунты | строгая маска email на сервере и в Flutter | `test_sec03_invalid_email_rejected`, `validators_test.dart` |
| Доступ к данным | Нарушение ограничения (UNIQUE, FK) посреди транзакции | частично записанные данные | `rollback()` в `save()`, атомарный `commit` | `test_db03`, `test_db07`, `test_db08`, `test_db09` |
| Доступ к данным | SQL-инъекция в поиске | чтение/удаление таблиц | только параметризованные `select().where()`, `contains(autoescape=True)` | `test_sec03_sql_injection…` |
| База данных SQLite | Блокировка при одновременной записи | задержки и `database is locked` | `timeout=30`, WAL-журнал (см. LOAD_TEST_REPORT.md) | Locust 100 VU |
| База данных | Повреждение/потеря файла | потеря данных | резервные копии `scripts/prepare_db` (backup перед миграцией), Docker-том | `test_migrations.py` |
| CI/CD | Падение теста или линтера | сломанная сборка попадёт в main | GitHub Actions блокирует PR; локальный `scripts.ci_local` | `test-results/ci-local/` |
| CI/CD | Секрет в репозитории | компрометация | секреты только в переменных окружения, `.env` в `.gitignore`, `test_sec09` | `test_sec09`, `test_sec10` |

## 3. Диаграммы (UML и схемы)

Исходники в редактируемом формате Mermaid — `docs/diagrams/mermaid/*.mmd` (открываются в mermaid.live, VS Code, GitHub); готовые изображения для отчёта — `docs/diagrams/png/*.png` и `docs/diagrams/svg/*.svg`. Все диаграммы построены по исходному коду (модели `app/database/models.py`, роутеры `app/routers/*`, слои `mobile/lib`, скрипты запуска `scripts/*`).

| № | Диаграмма | Исходник | Изображение |
|---|---|---|---|
| 1 | Общая архитектура | `01-architecture.mmd` | ![](docs/diagrams/png/01-architecture.png) |
| 2 | Use Case — варианты использования (гость, пользователь, администратор) | `02-use-case.mmd` | ![](docs/diagrams/png/02-use-case.png) |
| 3 | Class — классы моделей, сервисов и мобильного клиента | `03-class.mmd` | ![](docs/diagrams/png/03-class.png) |
| 4 | ER — база данных (lab.db и основные таблицы database.db) | `04-er.mmd` | ![](docs/diagrams/png/04-er.png) |
| 5 | Sequence — вход по логину и открытие панели администратора | `05-sequence-login.mmd` | ![](docs/diagrams/png/05-sequence-login.png) |
| 6 | Component — компоненты и интерфейсы | `06-component.mmd` | ![](docs/diagrams/png/06-component.png) |
| 7 | Deployment — развёртывание (ноутбук, эмулятор, Docker) | `07-deployment.mmd` | ![](docs/diagrams/png/07-deployment.png) |
| 8 | User Flow — путь пользователя | `08-user-flow.mmd` | ![](docs/diagrams/png/08-user-flow.png) |
| 9 | Блок-схема процесса авторизации | `09-auth-flowchart.mmd` | ![](docs/diagrams/png/09-auth-flowchart.png) |

Перегенерация изображений: `python -m scripts.render_diagrams` (нужен Node.js; mermaid-cli запускается через `npx`, в зависимости проекта не добавляется).

## 4. Структура папок

```
app/                  backend (routers, services, database, frontend/ui.py)
frontend/             React PWA (+ vitest-тесты *.test.tsx)
mobile/               Flutter: lib/{screens,widgets,providers,repositories,services,models,utils,theme}
  test/unit           unit-тесты бизнес-логики
  test/widget         UI (widget) тесты
  integration_test/   сквозные тесты на эмуляторе против реального FastAPI
tests/                pytest backend (регрессия ЛР 1–7, 10–11)
tests/lab8/           ЛР 8: test_integration_api.py, test_database.py, test_security.py
load_tests/           Locust: locustfile.py, run_load_tests.py, make_report.py, results/
test-results/         junit-XML, журналы CI, отчёты ruff/bandit/pip-audit
docs/diagrams/        architecture.png; mermaid/ (исходники 9 диаграмм), png/, svg/
docs/lab11/screenshots/  реальные скриншоты эмулятора
.github/workflows/    ci.yml
```
