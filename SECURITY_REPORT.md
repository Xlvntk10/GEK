# SECURITY_REPORT — проверка безопасности Academy AI (ЛР 8, ЛР 11)

Дата проверки: 08.12.2026. Все результаты получены реальным запуском на компьютере разработчика (Windows 11, Python 3.13.15); файлы-доказательства лежат в `test-results/`.

## 1. Сводка

| Проверка | Инструмент | Результат | Доказательство |
|---|---|---|---|
| Автоматизированные сценарии безопасности API | pytest, `tests/lab8/test_security.py` | **PASS** — 10 сценариев SEC01–SEC10 (13 тест-функций, 23 проверки с параметрами) | `test-results/lab8-junit.xml` |
| Статический анализ кода Python | ruff (правила E9, F, S — Pyflakes + flake8-bandit) | **All checks passed!** (до исправлений — 10 замечаний, исправлены) | `test-results/static/ruff.txt` |
| Анализ безопасности кода | bandit 1.9.4, `bandit -r app` | **No issues identified** (2 746 строк; до исправлений — B608 Medium и B105 Low) | `test-results/static/bandit-app.txt` |
| Уязвимые зависимости | pip-audit 2.10.1, `requirements.txt` | **No known vulnerabilities found** | `test-results/static/pip-audit.txt` |
| Поиск секретов в исходниках | `test_sec09` (регулярные выражения: приватные ключи, `sb_secret_`, AWS, GitHub, JWT, пароли в URL БД) | **PASS** — реальных секретов нет; найденные строки — заглушки (`URL_ENCODED_PASSWORD`, `[YOUR-DATABASE-PASSWORD]`) | pytest |
| Безопасность мобильного приложения | flutter test + ревью кода | **PASS** — см. раздел 4 | `docs/lab11/evidence/` |

## 2. Автоматизированные сценарии (backend)

| ID | Сценарий | Что проверяется | Статус |
|---|---|---|---|
| SEC01 | Хранение паролей | в БД только `scrypt$соль$хеш`; одинаковые пароли дают разные хеши; неверный пароль и «открытый текст» не проходят `verify_password` | PASS |
| SEC02 | Требования к паролю | 8–128 символов, буквы **и** цифры: `short1`, `lettersonly`, `1234567890`, пустой → 422 | PASS |
| SEC03 | Валидация ввода и SQL-инъекции | неверный email (в т.ч. `<script>@x.kz`) → 422; `' OR '1'='1`, `"; DROP TABLE` в поиске и при входе безвредны; лишние поля (`owner_id`, `is_admin`) и слишком длинные значения → 422 | PASS |
| SEC04 | Токены | в БД хранится только SHA-256 токена; после выхода токен → 401; просроченный токен → 401 | PASS |
| SEC05 | Разграничение прав | пользователь B не читает и не удаляет слова пользователя A (404); гость не видит личных слов | PASS |
| SEC06 | Перебор паролей | 5 неудачных входов → 6-й запрос 429, даже с верным паролем | PASS |
| SEC07 | Защита данных в ответах | в ответах нет `password`/хеша; `/me` возвращает только `id`, `email`, `name`; заголовок `X-Content-Type-Options: nosniff` | PASS |
| SEC08 | Отсутствие конфиденциальных данных в логах | журнал `academy.auth` пишет события `register/login/login_failed` с маской `s***@academy.test`; пароль, токен и полный email в логе отсутствуют | PASS |
| SEC09 | Нет паролей и токенов в исходном коде | сканирование всех файлов репозитория | PASS |
| SEC10 | Секреты из переменных окружения | `SUPABASE_PUBLISHABLE_KEY`, `ACADEMY_DATABASE_URL` читаются из `os.environ`; `.env` и `*.db` в `.gitignore`; `.env.example` содержит только заглушки | PASS |

Дополнительно (интеграционные тесты `tests/lab8/test_integration_api.py`): 401 на всех операциях с поддельным/битым заголовком `Authorization` (IT10), 403 для изменяющего запроса основного API с чужого `Origin` или без него (IT13, защита от CSRF), 400 на некорректный JSON (IT04–IT05).

## 3. Найденные и исправленные проблемы

| ID | Проблема | Критичность | Исправление | Повторная проверка |
|---|---|---|---|---|
| BUG10 | Регистрация принимала email `<script>@x.kz` (маска `^[^\s@]+@…` допускала `<`, `>` и кавычки) — риск XSS в клиентах | Medium | строгая маска email в `app/routers/mobile_auth.py` и `mobile/lib/utils/validators.dart` | `test_sec03_invalid_email_rejected` PASS, `validators_test.dart` PASS |
| SEC-A1 | bandit B608: SQL собирался f-строкой (`/api/health`) — имя таблицы было константой, но шаблон опасный | Low (ложноположительно, но исправлено) | два фиксированных запроса без подстановки | bandit: No issues |
| SEC-A2 | Синтаксически неверный JSON возвращал 422 вместо 400 | Low | обработчик `malformed_json_is_400` в `app/main.py` | IT04, IT05 PASS |
| SEC-A3 | Не было журнала событий авторизации — нечем расследовать перебор | Low | `mobile_auth.audit()` с маской email | SEC08 PASS |
| BUG11 | При 100 одновременных пользователях пул соединений исчерпывался → 500 и отказ в обслуживании (24 % ошибок) | High (доступность) | пул SQLite 20+30, соединение возвращается в пул до проверки scrypt | LOAD_TEST_REPORT.md, `test_db12`, `test_db13` PASS |
| B105 | bandit: строка `"bearer"` похожа на пароль | — (ложное срабатывание) | помечено `# nosec B105` с пояснением | — |

## 4. Мобильное приложение (ЛР 11)

| Требование | Реализация | Проверка |
|---|---|---|
| Скрытие пароля | `obscureText` в полях пароля (`login_screen.dart` с кнопкой «показать», `register_screen.dart`) | widget-тест `auth_flow_test.dart` |
| Безопасное хранение | токен — в `flutter_secure_storage` (Android Keystore/EncryptedSharedPreferences), а не в SharedPreferences | `token_storage.dart`, `repositories_test.dart` |
| Пароли не хранятся | пароль не сохраняется на устройстве; на сервере — только хеш scrypt | ревью кода, SEC01 |
| Некорректные данные | валидация email, пароля, совпадения паролей, обязательных полей слова, длины полей; сервер повторно проверяет (Pydantic) | `validators_test.dart`, E01–E08 в TEST_CASES.md |
| Разграничение прав | каждый пользователь видит только свои слова (сервер фильтрует по владельцу токена) | SEC05, IT11, TC-NEG |
| Выход | подтверждение → `POST /logout` (токен отозван на сервере) → токен и кеш словаря удалены с устройства | TC10, `auth_flow_test.dart`, SEC04 |
| 401 во время работы | `AuthController.sessionExpired()` очищает токен и открывает вход | `repositories_test.dart` («ответ 401 на словарь завершает сессию») |

## 5. Команды

```powershell
.\.venv\Scripts\python -m pytest tests/lab8/test_security.py -v
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m bandit -r app
.\.venv\Scripts\python -m pip_audit -r requirements.txt
```

## 6. Остаточные риски

* Ограничение перебора хранится в памяти процесса: при нескольких процессах uvicorn или перезапуске счётчик сбрасывается. Для production — Redis или таблица попыток.
* Мобильный клиент в режиме разработки работает по HTTP (`10.0.2.2`). В production нужен HTTPS (облачная конфигурация проекта требует HTTPS, см. `app/main.py`).
* Гостевой демо-словарь (без токена) общий для всех гостей — это учебная песочница для Swagger и Streamlit; личные данные хранятся только у авторизованных пользователей.
