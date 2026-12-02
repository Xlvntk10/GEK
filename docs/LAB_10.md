# ЛР 10 — Разработка мобильного приложения Academy AI (Flutter)

> Первая версия отчёта (локальный профиль без входа) сохранена в [lab10/](lab10/). Здесь описана доработанная версия.

## 1. Что изменилось после доработки

| Было | Стало |
|---|---|
| Выбор имени локального профиля, без аккаунта | Регистрация, вход и выход через реальный backend (`/api/mobile/auth/*`) |
| Нет токенов | Bearer-токен в `flutter_secure_storage` (Android Keystore / iOS Keychain) |
| Весь UI в одном `presentation/app.dart` (1211 строк) | 34 файла в папках `screens`, `widgets`, `models`, `services`, `repositories`, `providers`, `utils`, `theme` |
| CRUD только черновиков IELTS (удаление через POST) | Полный CRUD «Личного словаря» через GET/POST/PATCH/DELETE `/api/words` + прежний CRUD черновиков IELTS |
| Поиск/фильтр только на клиенте | Поиск, фильтр и сортировка словаря выполняются сервером (query-параметры), офлайн — локально над кешем |

Существующая функциональность (уроки, теория, IELTS Studio, профиль, офлайн-кеш библиотеки) сохранена.

## 2. Структура проекта

```
mobile/lib/
├── main.dart                 сборка зависимостей: services → repositories → providers → UI
├── app.dart                  MaterialApp, выбор «вход / главная» по AuthStatus
├── models/                   AppUser, Word + WordQuery, StudySnapshot, Json
├── services/                 ApiClient (HTTP, Bearer, ошибки), TokenStorage (secure), CacheService (офлайн)
├── repositories/             AuthRepository, WordsRepository, AcademyRepository
├── providers/                AuthController, WordsController, StudyController (ChangeNotifier)
├── screens/                  10 экранов (login, register, dashboard, lessons, lesson, words, word_form, studio, editor, profile) + home_shell
├── widgets/                  common (pageList, formPage, panel, notice), confirm_dialog, status_banner, word_card
├── utils/                    validators.dart, filters.dart
└── theme/                    app_theme.dart
mobile/test/                  unit/, widget/, helpers/ (FakeBackend)
mobile/integration_test/      сквозной сценарий на эмуляторе против настоящего FastAPI
```

## 3. Авторизация

1. **Регистрация** — `POST /api/mobile/auth/register` `{name, email, password}` → `201 {access_token, user}`. Сервер хеширует пароль `scrypt` с солью, email приводится к нижнему регистру, повторный email → `409`.
2. **Вход** — `POST /api/mobile/auth/login` → `200` или `401 «Неверный email или пароль»` (одинаковый ответ для неизвестного email). После 5 ошибок за 10 минут → `429`.
3. **Хранение токена** — `SecureTokenStorage` (`lib/services/token_storage.dart`) пишет токен только в `flutter_secure_storage`. В `SharedPreferences` хранится лишь публичный профиль (id, имя, email) для офлайн-входа.
4. **Автовход** — `AuthRepository.restore()`: токен есть → `GET /me`; `401` → токен удаляется и открывается вход; нет сети → вход по сохранённому профилю в офлайн-режиме.
5. **Выход** — подтверждение в диалоге → `POST /logout` (сервер удаляет хеш токена) → токен и кеш словаря удаляются с устройства. Даже без сети токен локально удаляется.
6. **Истёкшая сессия** — любой `401` от `/api/words` вызывает `AuthController.sessionExpired()` и возвращает на экран входа.

На сервере в базе хранится только SHA-256 от токена (`AuthToken.token_hash`), поэтому утечка базы не даёт рабочих токенов.

## 4. CRUD, поиск, фильтр, сортировка

| Операция | UI | API |
|---|---|---|
| Create | FAB «+ Слово» → форма | `POST /api/words` → 201 |
| Read | список, pull-to-refresh | `GET /api/words?search=&skill=&is_learned=&sort_by=&order=` |
| Update | нажатие на карточку → форма; кружок «выучено» | `PATCH /api/words/{id}` только изменённые поля |
| Delete | корзина → диалог «Удалить слово?» → «Удалить» | `DELETE /api/words/{id}` |

Поиск отправляется с задержкой 350 мс (`WordsController.search`). Фильтры: навык (чипы), статус «Все/Учу/Выучено». Сортировка: по дате, алфавиту, сложности; кнопка направления ↑/↓.

## 5. Уведомления, валидация, офлайн

* **Уведомления:** SnackBar «Слово … добавлено», «Изменения сохранены», «Слово … удалено», красный SnackBar для ошибок; жёлтая плашка `StatusBanner` в офлайн-режиме.
* **Валидация (клиент):** `lib/utils/validators.dart` — email, пароль (8+ символов, буквы и цифры), подтверждение, имя ≤ 40, слово ≤ 80, перевод ≤ 120, пример ≤ 300. Формы строятся в `SingleChildScrollView` (`formPage`), чтобы `Form.validate()` проверял и поля за пределами экрана (см. BUG06 в [LAB_11](LAB_11.md)).
* **Валидация (сервер):** Pydantic-схемы `app/word_schemas.py`, `app/routers/mobile_auth.py` → 422 с понятным текстом.
* **Офлайн:** словарь кешируется по пользователю и адресу сервера (`WordsRepository.cacheKey`), библиотека — `AcademyRepository.cacheKey`. Без сети данные читаются из кеша, кнопки изменения отключены, попытка записи даёт сообщение «Офлайн-режим: изменения доступны после подключения».

## 6. Запуск

```powershell
.\.venv\Scripts\python -m scripts.mobile_lab_server --port 8027          # изолированный API
powershell -File scripts\mobile.ps1 -Action run -ApiBaseUrl http://10.0.2.2:8027
powershell -File scripts\mobile.ps1 -Action build -ApiBaseUrl http://10.0.2.2:8027   # APK
```

`scripts/mobile.ps1` подключает папку проекта как диск `R:` — Flutter/Gradle не работают с путём «Рабочий стол» (кириллица и пробел).
