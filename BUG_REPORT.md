# BUG_REPORT — найденные ошибки, исправления и регрессионное тестирование

BUG01–BUG09 найдены при выполнении ЛР 11 (подробно: [docs/lab11/BUG_REPORT.md](docs/lab11/BUG_REPORT.md)). BUG10–BUG13 найдены 08.12.2026 при доработке под ЛР 8–11 — реальными тестами, нагрузочным прогоном и просмотром скриншотов с эмулятора.

Критичность: **Critical** — система недоступна/потеря данных · **High** — основная функция не работает · **Medium** — функция работает неверно · **Low** — косметика, окружение, тесты.

## Ошибки, найденные при доработке ЛР 8–11

### BUG10 — регистрация принимает небезопасный email

| Поле | Значение |
|---|---|
| Компонент | Backend `POST /api/mobile/auth/register`; мобильная форма регистрации |
| Критичность | Medium (безопасность: риск XSS в клиентах, мусорные аккаунты) |
| Как найдено | автотест `tests/lab8/test_security.py::test_sec03_invalid_email_rejected[<script>@x.kz]` |
| Шаги | 1. `POST /api/mobile/auth/register` с `{"email": "<script>@x.kz", "password": "Ielts2026", "name": "X"}` |
| Ожидаемый результат | 422, адрес отклонён |
| Фактический результат | **201 Created**, аккаунт создан (маска `^[^\s@]+@[^\s@]+\.[^\s@]+$` пропускала `<`, `>`, кавычки); Flutter-валидатор тоже пропускал такой адрес |
| Исправление | строгая маска `^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$` в `app/routers/mobile_auth.py` и `mobile/lib/utils/validators.dart` |
| Повторная проверка | PASS: `test_sec03_invalid_email_rejected` (4 случая), `validators_test.dart` «опасные символы и домен без зоны отклоняются (BUG10)» |

### BUG11 — отказ в обслуживании при 100 одновременных пользователях

| Поле | Значение |
|---|---|
| Компонент | Backend: пул соединений SQLAlchemy, вход/регистрация |
| Критичность | **High** (доступность) |
| Как найдено | Locust, сценарий 100 VU / 3 мин (`load_tests/results/before/`) |
| Шаги | 1. `python -m load_tests.run_load_tests --label before` 2. Дождаться сценария u100 |
| Ожидаемый результат | ≈100 RPS, ошибок нет (как линейное продолжение 5/20/50 VU) |
| Фактический результат | 605 запросов за 3 мин (3,9 RPS), **24,13 % ответов 500**, p95 89 с; в журнале `QueuePool limit of size 5 overflow 10 reached, connection timed out, timeout 30.00` |
| Причина | пул соединений 5 + 10 меньше пула потоков FastAPI (40); при регистрации/входе соединение удерживалось во время медленного scrypt |
| Исправление | `app/database/db.py`: `pool_size=20, max_overflow=30, pool_timeout=10` для SQLite; `app/routers/mobile_auth.py`: `session.rollback()` (возврат соединения) перед хешированием/проверкой пароля |
| Повторная проверка | PASS: 100 VU — 17 533 запроса, 97,8 RPS, **0 % ошибок**, p95 70 мс (`load_tests/results/after/`); регрессионные тесты `test_db12`, `test_db13` |

### BUG12 — некорректный JSON возвращал 422 вместо 400

| Поле | Значение |
|---|---|
| Компонент | Backend, обработка ошибок запроса |
| Критичность | Low (неверный код ответа) |
| Шаги | `POST /api/words` с телом `{"term": "word", ` и `Content-Type: application/json` |
| Ожидаемый результат | 400 Bad Request — синтаксическая ошибка клиента |
| Фактический результат | 422 Unprocessable Entity, как при неверных значениях полей |
| Исправление | обработчик `malformed_json_is_400` в `app/main.py` (ошибки типа `json_invalid` → 400 «Некорректный JSON в теле запроса»; ошибки валидации полей остаются 422) |
| Повторная проверка | PASS: `test_it04_malformed_json_returns_400` (3 случая), `test_it05` (PATCH и вход) |

### BUG13 — показатели на главном экране телефона раскладывались 2 + 1

| Поле | Значение |
|---|---|
| Компонент | Flutter, `dashboard_screen.dart` |
| Критичность | Low (UI) |
| Как найдено | скриншот integration-теста на эмуляторе Pixel 7 Pro (`docs/lab11/screenshots/03-home.png`, первый прогон) |
| Шаги | войти → Главная |
| Ожидаемый результат | «Опыт», «Серия», «Уроки» в одном ряду |
| Фактический результат | плитки фиксированной ширины 140 px: две в первом ряду, третья одна во втором, справа пустое место |
| Исправление | `Row` + `Expanded`, значение в `FittedBox` (не переполняется на 320 px) |
| Повторная проверка | PASS: `docs/lab11/screenshots/06b-home-progress.png`; widget-тест «навигация по 5 разделам без переполнения» на 320/390/600 px |

### BUG14 — регрессия после исправления BUG11: падение при in-memory SQLite

| Поле | Значение |
|---|---|
| Компонент | Backend, `app/database/db.py:make_engine` |
| Критичность | Medium (регрессия; ломает запуск с `sqlite://`) |
| Как найдено | локальный CI `python -m scripts.ci_local` — шаг pytest упал на `tests/test_production.py::test_production_refuses_ephemeral_sqlite` (журнал `test-results/ci-local/pytest-regression-found.txt`) |
| Шаги | `make_engine("sqlite://")` |
| Ожидаемый результат | engine создаётся (production-проверка затем отказывает по своей логике) |
| Фактический результат | `TypeError: Invalid argument(s) 'max_overflow','pool_timeout' sent to create_engine(), using configuration SQLiteDialect_pysqlite/SingletonThreadPool` |
| Исправление | параметры пула передаются только для файловой SQLite; для `sqlite://` и `:memory:` — пул по умолчанию |
| Повторная проверка | см. регрессионное тестирование ниже — весь pytest зелёный |

Это пример того, зачем нужен CI: оптимизация прошла целевые тесты ЛР 8, но сломала старый тест, и конвейер это поймал до публикации.

### BUG15 — исчерпание пула соединений с БД при 125–150 пользователях

| Поле | Значение |
|---|---|
| Компонент | Backend, `app/services/mobile_auth.py:optional_user` |
| Критичность | High (ошибки 500 и падение пропускной способности под нагрузкой) |
| Как найдено | нагрузочный тест этапа 2 (`load_tests/results/stage2-before/`, журнал `u150_server.log`) |
| Шаги | `python -m load_tests.run_load_tests --label stage2-before --only u125 u150` |
| Ожидаемый результат | error rate ≈ 0 %, RPS растёт вместе с числом пользователей |
| Фактический результат | 125 VU — 16 ошибок; 150 VU — 332 ошибки (2,16 %), RPS 86 вместо ~110, p99 21 с; в журнале `QueuePool limit of size 20 overflow 30 reached` |
| Причина | проверка токена держала соединение `lab.db`, пока обработчик ждал свободный поток (лимит 40) — 50 соединений были заняты простаивающими запросами |
| Исправление | после проверки токена `session.expunge(user)` + `session.rollback()`: соединение сразу возвращается в пул |
| Повторная проверка | `tests/lab8/test_database.py::test_db14_…` PASS; `stage2-after`: 125 VU — 0 ошибок, 150 VU — 0,49 % (все в волне регистраций первых 13 с), RPS 120. Подробно: LOAD_TEST_REPORT.md §10–11 |

## Ошибки ЛР 11 (кратко)

| ID | Ошибка | Критичность | Статус |
|---|---|---|---|
| BUG01 | Поле сортировки «Уроки» выходило за экран на 320/390 px | Medium | исправлено, PASS |
| BUG02 | `flutter test` не работал из пути с кириллицей | High (окружение) | обход через `subst R:`, PASS |
| BUG03 | Устаревший импорт `material.dart` | Low | исправлено, PASS |
| BUG04 | `await` у void-метода в integration-тесте | Medium | исправлено, PASS |
| BUG05 | Kotlin incremental cache на разных дисках C:/R: | High (сборка) | `kotlin.incremental=false`, PASS |
| BUG06 | Форма слова на маленьком экране не валидировала невидимые поля | Medium | `formPage`, PASS |
| BUG07 | Дубликаты слов в общем словаре (`UNIQUE` с `NULL`) | Medium | явная проверка → 409, PASS |
| BUG08 | `testTextInput.hide()` на реальном эмуляторе | Low (тест) | `unfocus()`, PASS |
| BUG09 | Проверка офлайн-режима до завершения загрузки | Low (тест) | ожидание состояния, PASS |

## Регрессионное тестирование (08.12.2026, после всех исправлений)

| Набор | Команда | Результат |
|---|---|---|
| Backend, все тесты | `python -m pytest` | 255 passed, 62 skipped (PostgreSQL), 0 failed — `test-results/ci-local/pytest.txt` |
| Backend, ЛР 8 | `python -m pytest tests/lab8` | 58 passed, 0 failed — `test-results/ci-local/pytest-lab8.txt` |
| Frontend (React) | `npm test` в `frontend/` | 16 файлов, 59 passed; `npm run build` успешно — `test-results/ci-local/frontend-*.txt` |
| Flutter unit + widget | `scripts\mobile.ps1 -Action test` | 38 passed, 0 failed (`test-results/flutter-test.txt`) |
| Flutter analyze | `scripts\mobile.ps1 -Action analyze` | No issues found (`test-results/flutter-analyze.txt`) |
| Flutter integration (эмулятор Android, реальный FastAPI) | `scripts\mobile.ps1 -Action integration -ApiBaseUrl http://10.0.2.2:8027` | All tests passed (`test-results/flutter-integration.txt`) |
| Нагрузка 5/20/50/100 VU | `python -m load_tests.run_load_tests --label after` | 0 % ошибок во всех сценариях |

Исправления не нарушили существующий функционал: все тесты, проходившие до доработки (pytest, vitest, Flutter), проходят и после неё.
