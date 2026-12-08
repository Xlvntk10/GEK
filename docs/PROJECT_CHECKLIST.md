# PROJECT_CHECKLIST — Academy AI, ЛР 1–11

Статус: ✅ выполнено и проверено · ⚠️ выполнено с оговоркой · ❌ не выполнено.
Команды PowerShell выполняются из корня проекта. `.\.venv\Scripts\python` можно заменить на `python` в активированном окружении.

## ЛР 1. Проектирование, Git, структура (10 баллов)

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| ER-диаграмма ≥ 3 связанных сущностей (2) | ✅ | `docs/er_diagram.png`, `docs/er_diagram.dot`, Mermaid в `README.md` | открыть PNG | Skill → Lesson → Exercise → Attempt; AppUser → StudyWord/AuthToken |
| Репозиторий с `.gitignore`, venv не попадает (2) | ✅ ⚠️ | `.gitignore` | `git check-ignore .venv venv database.db` | строки `venv/`, `.venv/`, `*.db`, `.env`. ⚠️ Публичный GitHub-репозиторий создаёт и пушит студент (см. «Что сделать вручную») |
| Структура API / БД / UI и requirements.txt (3) | ✅ | `app/database`, `app/routers`, `app/frontend`, `requirements.txt` | `pip install -r requirements.txt` | дерево в README, раздел 7 |
| Понимание назначения файлов (3) | ✅ | `README.md`, `docs/DEFENSE.md` | — | рассказ по разделу 7 README |

## ЛР 2. ORM и seed (10)

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| Все сущности в models.py (2) | ✅ | `app/database/models.py` | открыть файл | классы `Skill`, `Lesson`, `Exercise`, `Attempt`, `AppUser`, `AuthToken`, `StudyWord` |
| foreign_key + Relationship (3) | ✅ | там же | — | `lesson.skill_id` + `Relationship(back_populates=...)`, `StudyWord.owner_id` с `ondelete=CASCADE` |
| seed.py создаёт БД без ошибок (2) | ✅ | `seed.py`, `app/database/db.py` | `.\.venv\Scripts\python seed.py` | «Тестовые данные уже добавлены» / «Готово: 5 демо-слов» |
| Модель Python vs таблица (3) | ✅ | `docs/DEFENSE.md` | — | `category_id` (колонка) vs `category` (объект) |

## ЛР 3. FastAPI GET/POST (10)

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| Сервер запускается, роутеры подключены (2) | ✅ | `app/main.py` (`include_router`) | `.\.venv\Scripts\python -m uvicorn app.main:app --reload` | http://127.0.0.1:8000/docs |
| GET список, GET по id (404), POST 201 (3) | ✅ | `app/routers/words.py` | `pytest tests/test_api.py -k "get or post"` | Swagger → words |
| Depends(get_session) (2) | ✅ | `app/database/db.py` (`get_lab_session`), `app/routers/exercises.py` (`get_session`) | — | `LabDB = Annotated[Session, Depends(get_lab_session)]` |
| Ручное тестирование Swagger, 422 (3) | ✅ | `docs/screenshots/lab3-swagger.png`, `lab4-swagger-words.png` | POST с `difficulty: -1` | ответ 422 |

## ЛР 4. PATCH, DELETE, фильтры (10)

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| PATCH частичное обновление (2) | ✅ | `words.py:update_word`, `app/word_schemas.py:WordUpdate` | `pytest tests/test_api.py -k patch` | меняется только `difficulty` |
| DELETE физически удаляет (2) | ✅ | `words.py:delete_word` | `-k delete` | после DELETE → GET/PATCH 404 |
| Фильтры query-параметрами (3) | ✅ | `words.py:list_words` | `GET /api/words?search=re&skill=writing&min_difficulty=2&max_difficulty=4&sort_by=term&order=asc` | `X-Total-Count`, безопасный `contains(autoescape=True)` |
| Обработка отсутствующего ID (3) | ✅ | `words.py:get_word` | `-k missing` | 404 «Слово с id=… не найдено» (и для чужих слов) |

## ЛР 5. Streamlit (10)

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| Приложение запускается (2) | ✅ | `app/frontend/ui.py` | `.\.venv\Scripts\streamlit run app/frontend/ui.py` | `docs/screenshots/lab5-streamlit.png` |
| Данные из БД через HTTP (3) | ✅ | `ui.py:api()`, `fetch_words()` | — | таблица `st.dataframe`, статус API в боковой панели |
| Поиск и форма добавления (3) | ✅ | `ui.py` вкладки | ввести «re», добавить слово | `st.text_input` → `params={'search': ...}`, `st.form("add_form")` → `st.success` |
| Клиент-сервер (2) | ✅ | `docs/DEFENSE.md` | остановить backend | «Бэкенд недоступен по адресу …» вместо трассировки |

## ЛР 6. Docker (10)

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| Dockerfile для обоих компонентов (2) | ✅ | `Dockerfile`, `Dockerfile.frontend` | — | сначала requirements → pip install, потом код (кэш слоёв), non-root, HEALTHCHECK |
| docker-compose.yml, сервисы связаны (3) | ✅ | `docker-compose.yml` | `docker compose config` | `depends_on: condition: service_healthy`, сеть `academy-net`, `BACKEND_URL=http://backend:8000` |
| Запуск одной командой (3) | ✅ | — | `docker-compose up --build` | 2 контейнера `healthy`, http://localhost:8501 и :8000/docs |
| Хост vs сеть Docker (2) | ✅ | `docs/DEFENSE.md` | — | DNS по имени сервиса, том `academy-data` |

## ЛР 7. Тесты и оформление (10)

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| ≥ 2–3 автотеста API (2) | ✅ | `tests/test_api.py` (24 теста) | `pytest` | 197 passed, 62 skipped (облачные PostgreSQL-тесты без внешней среды) |
| README по шаблону, схема ИС (3) | ✅ | `README.md` | — | курс, автор (ИС-24 А-4, Кусымбаев А. Т.), ER, стек, запуск, тесты |
| Стабильный запуск в Docker (2) | ✅ | — | `docker-compose down; docker-compose up --build` | CRUD через UI |
| Ответы на вопросы (3) | ✅ | `docs/DEFENSE.md` | — | таблица вопросов |

## ЛР 8. Интеграционное, нагрузочное, безопасностное тестирование, CI/CD

Полная таблица требований — [LAB_REQUIREMENTS.md](../LAB_REQUIREMENTS.md) (97 %).

| Критерий | Статус | Файл | Как проверить |
|---|---|---|---|
| Архитектура и ошибки компонентов | ✅ | `ARCHITECTURE.md`, `docs/diagrams/architecture.png` | — |
| Интеграционные тесты API, БД, Rollback | ✅ | `tests/lab8/` | `pytest tests/lab8 -v` (58 passed) |
| Нагрузка 5/20/50/100 VU, CPU/RAM, графики, оптимизация | ✅ | `LOAD_TEST_REPORT.md`, `load_tests/` | `python -m load_tests.run_load_tests` |
| Безопасность, статический анализ | ✅ | `SECURITY_REPORT.md`, `test-results/static/` | `ruff check .`, `bandit -r app` |
| GitHub Actions | ✅ ⚠️ | `.github/workflows/ci.yml`, `CI_CD.md` | локально `python -m scripts.ci_local`; ⚠️ на GitHub запустится после push |

## ЛР 9. Проектирование мобильного клиента

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| Трёхуровневая архитектура | ✅ | `docs/LAB_09.md` §2, `docs/lab9/architecture.png` | — | Presentation → providers → repositories/services → FastAPI |
| User Flow | ✅ | `docs/LAB_09.md` §4 | — | вход/автовход/офлайн/CRUD/выход |
| Схема данных | ✅ | `README.md` §2 | — | Mermaid ER |
| 5+ экранов | ✅ | `docs/LAB_09.md` §6 (10 экранов), `docs/lab9/wireframes.svg`, `prototype.html` | — | таблица экранов |

## ЛР 10. Flutter-приложение

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| Вход, регистрация, выход | ✅ | `lib/screens/login_screen.dart`, `register_screen.dart`, `profile_screen.dart`; `app/routers/mobile_auth.py` | widget-тест `auth_flow_test.dart` | регистрация → главная → «Выйти» → вход |
| Полный CRUD через реальный backend | ✅ | `lib/repositories/words_repository.dart`, `/api/words` | integration test | создать, изменить, удалить слово |
| Поиск, фильтр, сортировка | ✅ | `lib/screens/words_screen.dart`, `lib/models/word.dart:WordQuery` | `words_screen_test.dart` | query-параметры в запросе |
| Подтверждение удаления | ✅ | `lib/widgets/confirm_dialog.dart` | — | «Удалить слово?» → Отмена/Удалить |
| Уведомления | ✅ | `lib/widgets/common.dart:notice`, `status_banner.dart` | — | SnackBar, офлайн-плашка |
| Валидация | ✅ | `lib/utils/validators.dart` + Pydantic | `validators_test.dart` | ошибки под полями |
| Офлайн-режим | ✅ | `lib/services/cache_service.dart`, `WordsController.load` | `repositories_test.dart`, `words_screen_test.dart` | остановить сервер → копия, изменения заблокированы |
| Токены в защищённом хранилище | ✅ | `lib/services/token_storage.dart` (`flutter_secure_storage`) | — | токен не в SharedPreferences |
| Папки screens/widgets/models/services/repositories/providers/utils/theme/test | ✅ | `mobile/lib/*`, `mobile/test` | `Get-ChildItem mobile\lib` | 34 файла вместо одного app.dart на 1211 строк |

## ЛР 11. Тестирование

| Критерий | Статус | Файл | Как проверить | Что показать |
|---|---|---|---|---|
| TC01–TC10 | ✅ | `docs/LAB_11.md` §2, `docs/lab11/TEST_CASES.md` | — | 12 кейсов с фактическим результатом |
| 5+ ошибочных сценариев | ✅ | `docs/LAB_11.md` §3 | — | 8 сценариев (401, 409, 422, 404, 429, офлайн, …) |
| unit-, widget-, integration-тесты | ✅ | `mobile/test/unit`, `mobile/test/widget`, `mobile/integration_test` | `scripts\mobile.ps1 -Action test` / `-Action integration` | `docs/lab11/evidence/*` |
| flutter analyze и flutter test | ✅ | `docs/lab11/evidence/flutter-analyze.txt`, `flutter-tests.txt` | `scripts\mobile.ps1 -Action analyze` | «No issues found!», «All tests passed!» |
| Bug Report | ✅ | `docs/lab11/BUG_REPORT.md` | — | BUG01–BUG08 |
| APK | ✅ | `docs/lab11/evidence/apk-build.txt` | `scripts\mobile.ps1 -Action build` | `mobile/build/app/outputs/flutter-apk/app-debug.apk` |
| Скриншоты | ✅ | `docs/lab11/screenshots/` | — | 12 PNG из integration-теста |

## Документы

| Документ | Статус | Файл |
|---|---|---|
| LAB_09 / LAB_10 / LAB_11 | ✅ | `docs/LAB_09.md`, `docs/LAB_10.md`, `docs/LAB_11.md` |
| DEFENSE на казахском, сценарий 5–7 минут | ✅ | `docs/DEFENSE.md` |
| README | ✅ | `README.md` |
| Отчёт Word к защите | ✅ | `docs/Academy_AI_Report.docx` |

## Что сделать вручную перед защитой

1. ✅ Группа (ИС-24 А-4) и ФИО (Кусымбаев А. Т.) вписаны в `README.md` и титульный лист `docs/Academy_AI_Report.docx`.
2. ✅ Репозиторий опубликован: https://github.com/Xlvntk10/Academy-AI-2.0 (ветка `main`), CI GitHub Actions — 4 задания успешны.
3. Перед демонстрацией: запустить Docker Desktop, `docker-compose up --build`; для телефона — `python -m scripts.mobile_lab_server --port 8027 --shared-lab` (те же аккаунты, что на сайте) и эмулятор.
