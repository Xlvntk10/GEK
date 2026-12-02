# ЛР 11 — Тестирование мобильного приложения Academy AI

Дата прогона: 3 декабря 2026. Среда: Windows 11, Flutter 3.50.1 / Dart 3.14.0, эмулятор Android Pixel 7 Pro (`emulator-5554`), backend `scripts/mobile_lab_server.py` на копии баз.

## 1. Итог проверок

| Проверка | Команда | Результат | Журнал |
|---|---|---|---|
| Статический анализ | `scripts\mobile.ps1 -Action analyze` | **No issues found!** | [evidence/flutter-analyze.txt](lab11/evidence/flutter-analyze.txt) |
| Unit + widget | `scripts\mobile.ps1 -Action test` | **35 passed** (unit 22, widget 13) | [evidence/flutter-tests.txt](lab11/evidence/flutter-tests.txt) |
| Integration (эмулятор, настоящий API) | `scripts\mobile.ps1 -Action integration -ApiBaseUrl http://10.0.2.2:8027` | **All tests passed** (1 сквозной сценарий, 13 скриншотов) | [evidence/flutter-integration.txt](lab11/evidence/flutter-integration.txt) |
| Backend API словаря и авторизации | `pytest tests/test_api.py -v` | **24 passed** | [evidence/pytest-test_api.txt](lab11/evidence/pytest-test_api.txt) |
| Весь backend | `pytest` | **197 passed, 62 skipped** (skip — тесты облачной PostgreSQL без внешней среды) | [evidence/pytest.txt](lab11/evidence/pytest.txt), [backend-full.xml](lab11/evidence/backend-full.xml) |
| APK | `scripts\mobile.ps1 -Action build` | **Built** `mobile/build/app/outputs/flutter-apk/app-debug.apk` (225 МБ, debug) | [evidence/apk-build.txt](lab11/evidence/apk-build.txt) |

## 2. Виды тестов

| Уровень | Файлы | Что проверяется |
|---|---|---|
| Unit | `test/unit/validators_test.dart` | email, пароль, подтверждение, имя, слово/перевод/пример, адрес API, эссе |
| Unit | `test/unit/models_filters_test.dart` | JSON-модели, PATCH только изменённых полей, query-параметры, локальные фильтры и сортировка |
| Unit | `test/unit/repositories_test.dart` | Bearer-заголовок, коды ошибок ≠ офлайн, токен сохраняется/удаляется, автовход 200/401/офлайн, CRUD + офлайн-копия, 401 завершает сессию, кеш библиотеки |
| Widget | `test/widget/auth_flow_test.dart` | экран входа и валидация, регистрация, неверный пароль, навигация по 5 разделам на 320/390/600 px, выход с подтверждением |
| Widget | `test/widget/words_screen_test.dart` | пустое состояние, создание с валидацией и уведомлением, удаление Отмена/Удалить, поиск и фильтр через query-параметры, офлайн-плашка |
| Widget | `test/widget/editor_screen_test.dart` | подтверждение удаления черновика IELTS |
| Integration | `integration_test/app_test.dart` | регистрация → secure storage → уроки → CRUD словаря через UI с проверкой сервера → поиск → удаление → черновик IELTS → профиль → офлайн-старт → выход с отзывом токена |

Unit и widget-тесты работают поверх `test/helpers/fake_backend.dart` — поддельного API с тем же контрактом и кодами ошибок, что и FastAPI.

## 3. Тест-кейсы и ошибочные сценарии

Полные таблицы: [lab11/TEST_CASES.md](lab11/TEST_CASES.md) (TC01–TC12 и E01–E11, все PASS) и [TEST_CASES.csv](lab11/TEST_CASES.csv).

Негативные сценарии (11): пустая форма входа, неверный пароль (401), несовпадающие/слабые пароли (422), повторный email (409), дубликат слова (409), неверные данные слова (422), изменение удалённого/чужого слова (404), поддельный токен (401 → экран входа), перебор пароля (429), SQL-инъекция в поиске, удаление без сети.

## 4. Bug Report

[lab11/BUG_REPORT.md](lab11/BUG_REPORT.md) — 9 дефектов. Найдены тестами при доработке:

* **BUG06** (widget-тест): форма в `ListView` не валидировала поля вне экрана → `formPage` на `SingleChildScrollView`.
* **BUG07** (pytest): дубликаты в общем словаре из-за `NULL` в `UNIQUE` → явная проверка, 409.
* **BUG08, BUG09** (integration на эмуляторе): `testTextInput.hide()` недоступен на устройстве; асинхронный старт загрузки в офлайн-проверке.

## 5. Скриншоты (эмулятор, integration test)

| | | |
|---|---|---|
| ![](lab11/screenshots/01-login.png) Вход | ![](lab11/screenshots/02-register.png) Регистрация | ![](lab11/screenshots/03-home.png) Главная |
| ![](lab11/screenshots/04-library.png) Уроки | ![](lab11/screenshots/05-word-form.png) Форма слова | ![](lab11/screenshots/06-words-list.png) Словарь + уведомление |
| ![](lab11/screenshots/07-delete-confirmation.png) Подтверждение удаления | ![](lab11/screenshots/08-studio.png) IELTS Studio | ![](lab11/screenshots/09-editor-saved.png) Черновик сохранён |
| ![](lab11/screenshots/10-profile.png) Профиль | ![](lab11/screenshots/11-offline.png) Офлайн | ![](lab11/screenshots/12-logout-confirmation.png) Подтверждение выхода |
| ![](lab11/screenshots/13-logged-out.png) После выхода | | |

Веб-часть: [Streamlit](screenshots/lab5-streamlit.png), [Swagger words](screenshots/lab4-swagger-words.png).

## 6. Ограничения

* Проверка проведена на эмуляторе; физический телефон не подключался.
* APK — debug-сборка с адресом API `http://10.0.2.2:8027` (адрес компьютера из эмулятора). Для телефона нужна сборка с IP компьютера в Wi-Fi сети.
* 62 backend-теста облачной PostgreSQL пропущены: им нужна внешняя тестовая база Supabase.
