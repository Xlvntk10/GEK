# DEFENSE — пошаговая демонстрация преподавателю (ЛР 8–11)

Сценарий на 10–15 минут. Версия на казахском для ЛР 1–7 и 9–11: [docs/DEFENSE.md](docs/DEFENSE.md). Все команды — PowerShell из корня проекта.

## 0. Подготовка (за 10 минут до защиты)

```powershell
.\.venv\Scripts\python -m scripts.mobile_lab_server --port 8027          # окно 1: изолированный API для телефона
& "$env:LOCALAPPDATA\Android\Sdk\emulator\emulator.exe" -avd Pixel_7_Pro    # окно 2: эмулятор
powershell -File scripts\mobile.ps1 -Action run -ApiBaseUrl http://10.0.2.2:8027   # окно 3: приложение
```

Открыть заранее: `ARCHITECTURE.md`, `LOAD_TEST_REPORT.md`, `SECURITY_REPORT.md`, `TEST_CASES.md`, `.github/workflows/ci.yml`, папку `docs/lab11/screenshots/`.

## 1. ЛР 8 — архитектура (1 мин)

1. Открыть `docs/diagrams/architecture.png` (или Mermaid-схему в `ARCHITECTURE.md`).
2. Рассказать поток: Flutter → HTTP JSON + Bearer → FastAPI (middleware → Pydantic → роутер) → авторизация (scrypt, SHA-256 токена) → SQLModel → SQLite.
3. Показать таблицу «Возможные ошибки компонентов» (по 2+ на компонент, у каждой — защита и тест).

## 2. ЛР 8 — интеграционные тесты и тесты БД (2 мин)

```powershell
.\.venv\Scripts\python -m pytest tests/lab8 -v
```

Показать в выводе: `test_it01` (полный CRUD), `test_it04` (битый JSON → 400), `test_it07` (404), `test_it09`/`test_it10` (401), `test_it13` (403 с чужого сайта), `test_db07`/`test_db08` (Rollback), `test_db11` (тестовая база отдельная). Объяснить: каждый тест получает свою временную базу в `tmp_path`, реальные данные не трогаются.

## 3. ЛР 8 — нагрузочное тестирование (2 мин)

1. Открыть `LOAD_TEST_REPORT.md`: таблицы before/after, графики `load_tests/results/charts/`.
2. Главная история: при 100 пользователях было **24 % ошибок 500** (исчерпание пула соединений) → нашли причину по журналу → исправили пул и освобождение соединения до scrypt → **0 % ошибок, 97,8 RPS, p95 70 мс**.
3. Живая короткая демонстрация (10 секунд на сценарий):

```powershell
.\.venv\Scripts\python -m load_tests.run_load_tests --label demo --quick --only u005 u020
```

## 4. ЛР 8 — безопасность и статический анализ (1,5 мин)

```powershell
.\.venv\Scripts\python -m pytest tests/lab8/test_security.py -v
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m bandit -r app
```

Показать `SECURITY_REPORT.md`: SEC01 (хеш scrypt), SEC06 (429 после 5 попыток), SEC08 (в логах `s***@academy.test`, нет паролей и токенов), SEC09 (нет секретов в коде), найденная уязвимость BUG10 (`<script>@x.kz`) и её исправление.

## 5. ЛР 8 — CI/CD (1,5 мин)

1. Открыть `.github/workflows/ci.yml`: 4 job (backend, frontend, mobile, docker), триггеры push и pull_request.
2. Неуспешный сценарий: `.\.venv\Scripts\python -m scripts.ci_local --inject-failure` → `[FAIL] … CI: FAILURE`.
3. Успешный сценарий: `test-results/ci-local/summary.json` (все шаги PASS). Рассказать про BUG14: CI сам поймал регрессию после оптимизации.

## 6. ЛР 9–10 — мобильное приложение на эмуляторе (3–4 мин)

| Шаг | Что показать | Требование |
|---|---|---|
| 1 | Экран входа: пароль скрыт, кнопка «глаз»; «Войти» с пустыми полями → ошибки | авторизация, валидация, скрытие пароля |
| 2 | «Зарегистрироваться»: пароли не совпадают → ошибка; email `<script>@x.kz` → «Неверный формат email»; затем корректная регистрация | регистрация, 3+ типа некорректных данных |
| 3 | Главная: XP, серия, уроки, **прогресс словаря** | Dashboard |
| 4 | Словарь → «+ Слово» → пустое слово → «Введите слово» → заполнить → SnackBar | Create, обязательные поля, уведомления |
| 5 | Нажать слово → изменить перевод → «Сохранить» | Update |
| 6 | Поиск «res», чип навыка, сортировка «По алфавиту» | поиск, фильтр, сортировка |
| 7 | Корзина → «Отмена» → корзина → «Удалить» | Delete с подтверждением |
| 8 | Галочка «выучено» → вернуться на Главную → процент изменился | связь экранов |
| 9 | Закрыть приложение и открыть снова → автовход, слова на месте | сохранение после перезапуска |
| 10 | Остановить сервер (окно 1, Ctrl+C) → «Обновить» → плашка «Офлайн», данные из кеша, кнопки изменения отключены; запустить сервер → «Обновить» | нет интернета, ошибки подключения |
| 11 | Уроки (фильтр/сортировка), IELTS Studio (черновик) | 5+ функций, единый дизайн |
| 12 | Профиль → «Выйти» → подтверждение → экран входа | выход |

Документы: `ARCHITECTURE.md` (три уровня: Presentation `screens/widgets` → Business `providers/utils` → Data `repositories/services/models`), `USER_FLOW.md` (схема навигации).

## 7. ЛР 11 — тесты мобильного приложения (2 мин)

```powershell
powershell -File scripts\mobile.ps1 -Action analyze     # No issues found!
powershell -File scripts\mobile.ps1 -Action test        # 38 tests: All tests passed!
```

Показать: `TEST_CASES.md` (TC01–TC16, NEG01–NEG12 со всеми полями), `BUG_REPORT.md` (BUG10–BUG14 с шагами, severity, повторной проверкой), `docs/lab11/screenshots/` (реальные скриншоты с эмулятора), `test-results/flutter-integration.txt` (сквозной тест на эмуляторе против настоящего API). APK: `mobile/build/app/outputs/flutter-apk/app-debug.apk` (`scripts\mobile.ps1 -Action build`).

## 8. Частые вопросы

| Вопрос | Ответ |
|---|---|
| Почему 404, а не 403, для чужого слова? | Так не раскрывается факт существования записи (защита от перебора id). 403 проект возвращает для запросов с чужого сайта (CSRF-защита). |
| Почему DELETE отвечает 200, а не 204? | Клиент получает сообщение «Слово … удалено» для уведомления; 200 с телом допустим по HTTP. |
| Где хранится токен на телефоне? | `flutter_secure_storage` — Android Keystore; в базе сервера — только SHA-256 токена. |
| Почему регистрация медленная под нагрузкой? | scrypt специально тяжёлый (защита от подбора); мы не ослабляли его ради скорости. |
| Почему GitHub Actions не запускался на GitHub? | Репозиторий не публиковался без разрешения автора; тот же конвейер прогнан локально (`scripts/ci_local.py`), после `git push` он запустится автоматически. |
