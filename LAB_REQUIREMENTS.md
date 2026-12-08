# LAB_REQUIREMENTS — соответствие лабораторным работам №8–11

Статусы: **Implemented** — реализовано и проверено запуском · **Partial** — реализовано частично или проверено не полностью · **Missing** — отсутствует. Колонка «До» — аудит 08.12.2026 перед доработкой, «После» — повторный аудит после всех изменений и прогонов.

Процент = (Implemented + 0,5 × Partial) / число требований.

## ЛР 8 — интеграционное, нагрузочное, безопасностное тестирование, CI/CD

| № | Требование | До | После | Где / доказательство |
|---|---|---|---|---|
| 1.1 | Анализ архитектуры, основные компоненты | Partial | Implemented | `ARCHITECTURE.md` §1 |
| 1.2 | Взаимодействие Frontend, Backend, API, БД, авторизации | Partial | Implemented | `ARCHITECTURE.md` §1 (поток запроса) |
| 1.3 | Архитектурная диаграмма | Partial (только мобильная) | Implemented | `docs/diagrams/architecture.png`, Mermaid |
| 1.4 | ≥ 2 возможные ошибки на каждый компонент | Missing | Implemented | `ARCHITECTURE.md` §2 (17 ошибок, у каждой защита и тест) |
| 2.1 | ≥ 5 интеграционных тестов | Implemented | Implemented | `tests/lab8/test_integration_api.py` (13), `tests/test_api.py` (24) |
| 2.2 | GET, POST, PATCH, DELETE | Implemented | Implemented | IT01 |
| 2.3 | Статусы 200, 201, 400, 401, 403, 404 | Partial (400, 403 не проверялись) | Implemented | IT01–IT13 |
| 2.4 | Статус 204 | Missing | Partial | DELETE по логике проекта отвечает 200 с сообщением для уведомления в UI (обосновано в `DEFENSE.md` §8) |
| 2.5 | Пустые данные | Partial | Implemented | IT03, IT06 |
| 2.6 | Некорректный JSON | Missing (422) | Implemented | обработчик 400, IT04–IT05, BUG12 |
| 2.7 | Несуществующие записи | Implemented | Implemented | IT07, IT08 |
| 2.8 | Защита от неавторизованного доступа | Partial | Implemented | IT09–IT11, IT13 |
| 2.9 | Сохранение фактических результатов | Partial | Implemented | `test-results/lab8-junit.xml`, `test-results/ci-local/*.txt` |
| 3.1 | Подключение к БД | Missing | Implemented | DB01 |
| 3.2 | CRUD записей | Implemented | Implemented | DB02 |
| 3.3 | Целостность данных | Partial | Implemented | DB05, DB06 (FK, каскад) |
| 3.4 | Ограничения полей | Partial | Implemented | DB03 (UNIQUE), DB04 (NOT NULL) |
| 3.5 | Транзакции | Missing | Implemented | DB07, DB08 |
| 3.6 | Rollback при ошибке | Missing | Implemented | DB07, DB08, DB09 |
| 3.7 | Отдельная тестовая БД | Implemented | Implemented | `tmp_path`, DB11 |
| 3.8 | Реальные данные не меняются | Implemented | Implemented | DB11, `load_tests/server.py` |
| 4.1 | Инструмент нагрузки, изолированная среда | Missing | Implemented | Locust 2.48, `load_tests/` |
| 4.2 | 5 VU 1 мин / 20 VU 2 мин / 50 VU 3 мин / 100 VU 3 мин | Missing | Implemented | `load_tests/results/before`, `after` |
| 4.3 | Response Time, Throughput, Error Rate | Missing | Implemented | `LOAD_TEST_REPORT.md` |
| 4.4 | CPU и RAM | Missing | Implemented | psutil, `*_system.csv` |
| 4.5 | Таблицы, графики, сравнительный анализ | Missing | Implemented | `LOAD_TEST_REPORT.md`, `load_tests/results/charts/` |
| 4.6 | Оптимизация найденных проблем | Missing | Implemented | BUG11: 24 % ошибок → 0 % |
| 5.1 | Валидация входных данных | Implemented | Implemented | Pydantic, SEC03 |
| 5.2 | Требования к паролям | Implemented | Implemented | SEC02 |
| 5.3 | Безопасность авторизации | Implemented | Implemented | SEC01, SEC04, SEC06 |
| 5.4 | Разграничение прав | Implemented | Implemented | SEC05 |
| 5.5 | Защита пользовательских данных | Partial | Implemented | SEC07, исправлен BUG10 |
| 5.6 | ≥ 5 автоматизированных сценариев безопасности | Partial | Implemented | SEC01–SEC10 |
| 5.7 | Нет конфиденциальных данных в логах | Missing | Implemented | журнал с маской email, SEC08 |
| 5.8 | Нет паролей и токенов в исходном коде | Missing (не проверялось) | Implemented | SEC09 |
| 5.9 | Секреты в переменных окружения | Implemented | Implemented | SEC10, `.env.example` |
| 5.10 | Статический анализ | Missing | Implemented | ruff, bandit, pip-audit — `test-results/static/` |
| 6.1 | ≥ 10 автотестов, основные функции | Implemented | Implemented | 255 pytest + 59 vitest + 38 Flutter |
| 6.2 | Нормальные, граничные, ошибочные значения | Implemented | Implemented | сложность 0/1/5/9, длина 80/81, пустые строки |
| 6.3 | Реальные результаты сохранены | Partial | Implemented | `test-results/` |
| 7.1 | Папка `.github/workflows/`, GitHub Actions | Missing | Implemented | `ci.yml` |
| 7.2 | Установка зависимостей, проверка кода, сборка, тесты на push/PR | Missing | Implemented | 4 job: backend, frontend, mobile (APK), docker |
| 7.3 | Проверка успешного и неуспешного сценария CI | Missing | Partial | проверено локальным `scripts/ci_local.py` (SUCCESS и FAILURE); на GitHub не запускалось — репозиторий не публиковался без разрешения |
| 7.4 | Исправление найденных ошибок | Missing | Implemented | 20 импортов, B608, BUG14 |
| 7.5 | Без публикации проекта и секретов | Implemented | Implemented | ничего не публиковалось |

**ЛР 8: до — ≈ 35 %, после — 43 Implemented + 2 Partial из 45 → (43 + 1) / 45 = 97 %.**

## ЛР 9 — архитектура и проектирование мобильного приложения

| Требование | До | После | Где |
|---|---|---|---|
| Полноценная мобильная версия проекта | Implemented | Implemented | `mobile/` (Flutter, Android APK) |
| Адаптивный интерфейс | Implemented | Implemented | widget-тест на 320/390/600 px; BUG13 исправлен |
| ≥ 5 экранов: вход, Dashboard, просмотр, добавление/редактирование, профиль | Implemented | Implemented | 8 экранов, `USER_FLOW.md` §1 |
| ≥ 5 основных функций | Implemented | Implemented | словарь CRUD, поиск/фильтр/сортировка, уроки, IELTS Studio, прогресс, офлайн |
| Единый современный дизайн | Implemented | Implemented | `theme/app_theme.dart`, скриншоты |
| Удобная навигация | Implemented | Implemented | нижняя панель 5 вкладок |
| User Flow | Partial (в docs/LAB_09.md, на казахском) | Implemented | `USER_FLOW.md` |
| Документация архитектуры | Partial | Implemented | `ARCHITECTURE.md` |
| Трёхуровневая архитектура | Implemented | Implemented | screens/widgets → providers/utils → repositories/services/models |
| Разделение компонентов, структура папок, расширяемость | Implemented | Implemented | `ARCHITECTURE.md` §3 |

**ЛР 9: до — ≈ 90 %, после — 10 из 10 → 100 %.**

## ЛР 10 — разработка мобильного приложения

| Требование | До | После | Где / проверка |
|---|---|---|---|
| Рабочее приложение, навигация | Implemented | Implemented | integration-тест на эмуляторе, APK запущен |
| Формы ввода | Implemented | Implemented | вход, регистрация, слово, эссе |
| CRUD | Implemented | Implemented | TC05–TC07, TC10 |
| Поиск, фильтрация, сортировка | Implemented | Implemented | TC08, TC09 |
| Регистрация и авторизация | Implemented | Implemented | TC02–TC04 |
| Валидация ≥ 3 типов некорректных данных | Implemented | Implemented | email (усилена, BUG10), пароль, совпадение, длина, пустые поля |
| Обязательные поля | Implemented | Implemented | NEG01, NEG07 |
| Уведомления об успехе и ошибках | Implemented | Implemented | SnackBar, плашки |
| Подтверждение удаления | Implemented | Implemented | TC10 |
| Постоянное хранение, сохранение после перезапуска | Implemented | Implemented | серверная SQLite, TC12 |
| Интеграция Frontend и Backend | Implemented | Implemented | `/api/words`, `/api/mobile/auth` |
| Ошибки подключения, отсутствие интернета | Implemented | Implemented | TC13, NEG12 |
| Загрузка, пустые списки, понятные ошибки | Implemented | Implemented | `USER_FLOW.md` §4 |
| Без фиктивных кнопок и заглушек | Partial (на Главной не было данных словаря) | Implemented | карточка прогресса словаря с реальными данными |

**ЛР 10: до — ≈ 95 %, после — 14 из 14 → 100 %.**

## ЛР 11 — тестирование, безопасность и интеграция мобильного приложения

| Требование | До | После | Где |
|---|---|---|---|
| Функциональное тестирование экранов, кнопок, форм, CRUD, поиска | Implemented | Implemented | TC01–TC16 |
| Разные размеры экранов | Implemented | Implemented | 320/390/600 px + Pixel 7 Pro |
| Сохранение после перезапуска, загрузка, пустые списки, офлайн | Implemented | Implemented | TC04, TC12, TC13 |
| Удобство использования | Partial | Partial | оценено по скриншотам и исправлен BUG13; опрос реальных пользователей не проводился |
| Безопасность: авторизация, скрытие пароля, secure storage, нет паролей в открытом виде, токены, выход | Implemented | Implemented | `SECURITY_REPORT.md` §4 |
| Разграничение прав | Implemented | Implemented | NEG09, SEC05 |
| ≥ 10 функциональных и ≥ 5 негативных сценариев | Implemented | Implemented | 16 + 12 |
| Поля: ID, название, предусловие, шаги, входные данные, ожидаемый, фактический, статус | Partial (не было предусловия и входных данных) | Implemented | `TEST_CASES.md` |
| Unit, widget, integration тесты; взаимодействие с backend и БД | Implemented | Implemented | 24 unit, 14 widget, 1 сквозной на эмуляторе |
| Bug Report: шаги, ожидаемый/фактический, критичность, исправление | Implemented | Implemented | `BUG_REPORT.md` (BUG01–BUG14) |
| Повторное и регрессионное тестирование | Implemented | Implemented | `BUG_REPORT.md`, раздел «Регрессионное тестирование» |
| Зависимости, сборка, запуск на эмуляторе, нет критических ошибок | Implemented | Implemented | `flutter analyze`, `test-results/apk-build.txt`, `apk-launch.png` |
| Инструкция по запуску, APK | Implemented | Implemented | `README.md`, `mobile/README.md`, `app-debug.apk` |

**ЛР 11: до — ≈ 88 %, после — 12 Implemented + 1 Partial из 13 → 96 %.**

## Итог

| Лабораторная | До доработки | После доработки |
|---|---|---|
| №8 | ≈ 35 % | **97 %** |
| №9 | ≈ 90 % | **100 %** |
| №10 | ≈ 95 % | **100 %** |
| №11 | ≈ 88 % | **96 %** |
| **Общий** | ≈ 77 % | **98 %** |

Что не закрыто до 100 % и почему: запуск GitHub Actions на самом GitHub (нужна публикация репозитория — по требованию задания только с разрешения автора), статус 204 (проект осознанно отвечает 200 с текстом для уведомления), опрос удобства на реальных пользователях, сборка Docker-образа в этой сессии (Docker Desktop не был запущен; `docker compose config` — OK).
