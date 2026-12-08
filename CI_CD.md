# CI_CD — автоматическая сборка и тестирование (ЛР 8)

## 1. GitHub Actions

Файл: [`.github/workflows/ci.yml`](.github/workflows/ci.yml). Запускается при **push** в `main`/`master`, при каждом **pull request** и вручную (`workflow_dispatch`). Права токена — только чтение (`permissions: contents: read`), секреты не требуются: тесты используют временные SQLite-базы и локальный режим входа.

| Job | Шаги | Что считается ошибкой |
|---|---|---|
| **backend** (ubuntu, Python 3.13) | установка `requirements-dev.txt`, `requirements-frontend.txt`, `requirements-ci.txt` (кеш pip) → `ruff check .` → `bandit -r app -ll` → `pip-audit` (информативно) → `pytest` (junit XML) → `pytest tests/lab8` → пробный Locust (10 с, 5 и 20 пользователей) → загрузка артефакта `backend-test-results` | замечание ruff, уязвимость bandit уровня Medium/High, любой упавший тест |
| **frontend** (Node 24) | `npm ci` → `npm test` (vitest) → `npm run build` (tsc + vite) | ошибка типов, теста или сборки |
| **mobile** (Java 17, Flutter 3.50.1) | `flutter pub get` → `flutter analyze` → `flutter test` → `flutter build apk --debug` → артефакт `academy-ai-debug-apk` | замечание анализатора, упавший тест, ошибка сборки |
| **docker** | `docker compose config` → `docker compose build` | ошибка Dockerfile или compose |

Если любой job падает, GitHub помечает коммит/PR красным крестиком, и PR нельзя слить при включённой защите ветки (Settings → Branches → Require status checks).

## 2. Локальная проверка того же конвейера

GitHub Actions выполняется только после публикации репозитория на GitHub; публикация не делалась без разрешения автора (требование ЛР 8). Поэтому те же шаги повторяет скрипт [`scripts/ci_local.py`](scripts/ci_local.py): каждый шаг пишет журнал в `test-results/ci-local/<шаг>.txt`, итог — в `summary.json`; первый упавший шаг останавливает конвейер с кодом 1, как в Actions.

```powershell
.\.venv\Scripts\python -m scripts.ci_local                    # успешный сценарий: все шаги
.\.venv\Scripts\python -m scripts.ci_local --inject-failure   # неуспешный сценарий
```

### Успешный сценарий

Фактический результат 08.12.2026, 22:10 (`test-results/ci-local/summary.json`):

```
[PASS] ruff (0.2 s)
[PASS] bandit (0.7 s)
[PASS] pytest (49.8 s)          255 passed, 62 skipped
[PASS] pytest-lab8 (12.7 s)     58 passed
[PASS] frontend-test (21.3 s)   16 файлов, 59 passed
[PASS] frontend-build (7.4 s)   tsc + vite build
[PASS] mobile-analyze (7.2 s)   No issues found!
[PASS] mobile-test (8.6 s)      38 passed
CI: SUCCESS
```

Сборка APK (`flutter build apk --debug`) и сквозной тест на эмуляторе выполнены отдельно: `test-results/apk-build.txt`, `test-results/flutter-integration.txt`. Шаг job **docker** локально не выполнен (NOT RUN): Docker Desktop не был запущен; проверена только конфигурация `docker compose config` — OK. Команда: `docker compose build`.

### Неуспешный сценарий (проверка, что CI действительно «краснеет»)

`--inject-failure` добавляет временный тест `assert 2 + 2 == 5` (вне репозитория, во временной папке). Фактический результат (`test-results/ci-local/summary-failure.json`):

```
[PASS] ruff (0.2 s)
[PASS] bandit (0.7 s)
[FAIL] pytest-injected-failure (1.4 s)
CI: FAILURE          → код выхода 1, следующие шаги не выполняются
```

## 3. Ошибки, найденные при настройке CI, и исправления

| Ошибка | Исправление |
|---|---|
| ruff: 20 неиспользуемых импортов (`app/planner_schemas.py`, `app/routers/exercises.py`, `app/services/horizon.py`, `scripts/*`) | удалены (`ruff --fix`, проверено полным pytest) |
| bandit B608 в `/api/health` | f-строка заменена двумя фиксированными SQL-запросами |
| Пользовательские правила ruff расходились с проектом | добавлен `ruff.toml` проекта: одинаковый результат локально и в CI |
| Инструменты ЛР 8 не были зафиксированы | `requirements-ci.txt` с точными версиями |
| **Регрессия BUG14**: первый полный прогон `ci_local` упал на `test_production_refuses_ephemeral_sqlite` — параметры пула, добавленные при оптимизации (BUG11), несовместимы с in-memory SQLite | пул задаётся только для файловой SQLite; повторный прогон — SUCCESS (`test-results/ci-local/pytest-regression-found.txt` → `pytest.txt`) |

## 4. Как запустить в GitHub (после разрешения автора)

```powershell
git remote add origin https://github.com/<логин>/applied-is-project-2026.git
git push -u origin master
```

Затем вкладка **Actions** → workflow **CI**. Для проверки неуспешного сценария на GitHub: создать ветку, сломать любой тест, открыть pull request — job `backend` станет красным; после отката — зелёным.
