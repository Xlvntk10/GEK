# ЛР 9 — Проектирование мобильного клиента Academy AI

> Исходные материалы ЛР 9 (на казахском, с прототипом и вайрфреймами) сохранены в [lab9/](lab9/).
> Этот файл — актуальная версия после доработки: вход по аккаунту, личный словарь, новая структура папок.

## 1. Анализ системы

Academy AI — система подготовки к IELTS. Серверная часть: FastAPI + SQLModel + SQLite/PostgreSQL. Клиенты: веб (React PWA), Streamlit (ЛР 5) и мобильное приложение Flutter. Все клиенты работают только через REST API; к базе напрямую не обращается ни один клиент.

Роли: **гость** (видит общий демо-словарь через Swagger/Streamlit), **зарегистрированный студент** (мобильное приложение: личный словарь, библиотека уроков, IELTS Studio, профиль).

## 2. Трёхуровневая архитектура

```mermaid
flowchart TB
  subgraph P["Presentation layer — lib/screens, lib/widgets, lib/theme"]
    LS[LoginScreen] & RS[RegisterScreen] & HS[HomeShell]
    DS[Dashboard] & LB[Lessons/Lesson] & WS[Words + WordForm] & ST[Studio + Editor] & PF[Profile]
  end
  subgraph B["Business logic — lib/providers, lib/utils"]
    AC[AuthController] & WC[WordsController] & SC[StudyController]
    V[Validation, filterWords, filterLessons]
  end
  subgraph D["Data layer — lib/repositories, lib/services, lib/models"]
    AR[AuthRepository] & WR[WordsRepository] & SR[AcademyRepository]
    API[ApiClient: HTTP + Bearer] & TS[(SecureTokenStorage<br/>Android Keystore)] & CS[(CacheService<br/>SharedPreferences JSON)]
  end
  subgraph S["Сервер"]
    F[FastAPI /api/*] --> DB[(SQLite database.db + lab.db)]
  end
  P --> B --> D
  AR & WR & SR --> API -->|HTTP/JSON| F
  API --> TS
  AR & WR & SR --> CS
```

Правило зависимостей: экраны знают только контроллеры (providers), контроллеры — только репозитории, репозитории — `ApiClient` и кеш. Бизнес-результат (баллы, проверка ответов, уникальность слова) считает сервер.

## 3. Функциональные требования

| ID | Требование | Реализация |
|---|---|---|
| FR01 | Регистрация | имя, email, пароль ≥ 8 с буквами и цифрами, подтверждение пароля; 409 при занятом email |
| FR02 | Вход / выход | Bearer-токен в `flutter_secure_storage`; выход отзывает токен на сервере |
| FR03 | Автовход | при запуске токен проверяется `GET /api/mobile/auth/me`; 401 → экран входа |
| FR04 | CRUD словаря | создать, просмотреть, изменить (PATCH только изменённых полей), удалить с подтверждением |
| FR05 | Поиск, фильтр, сортировка | поиск с задержкой 350 мс, фильтр навыка и статуса, сортировка по дате/алфавиту/сложности, направление |
| FR06 | Офлайн-режим | словарь, профиль и библиотека читаются из кеша; изменения блокируются с пояснением |
| FR07 | Уведомления | SnackBar об успехе/ошибке, жёлтая плашка офлайн-режима |
| FR08 | Валидация | на клиенте (формы) и на сервере (Pydantic, 422) |
| FR09 | Библиотека и IELTS | уроки с поиском/фильтром/сортировкой, черновики IELTS: создать, сохранить, завершить, удалить |
| FR10 | Адаптивность | ширина 320–600+ px без переполнения (widget-тест) |

## 4. User Flow

```mermaid
flowchart LR
  A[Запуск] --> T{Токен в Keystore?}
  T -->|нет| L[Вход]
  T -->|да| M{GET /me}
  M -->|200| H[Главная]
  M -->|401| L
  M -->|нет сети| H2[Главная офлайн из кеша]
  L -->|Нет аккаунта| R[Регистрация] -->|201| H
  L -->|200| H
  L -->|401| L
  H --> W[Личный словарь]
  W --> S[Поиск / фильтр / сортировка]
  W --> N[Новое слово] -->|POST 201| W
  W --> E[Изменить] -->|PATCH 200| W
  W --> X{Удалить?} -->|Да: DELETE| W
  X -->|Отмена| W
  H --> LB[Уроки] --> LT[Теория]
  H --> I[IELTS Studio] --> ED[Редактор черновика]
  H --> P[Профиль] --> Q{Выйти?} -->|Да| L
```

## 5. Схема данных и API

ER-схема словаря и аккаунтов — в [README](../README.md#2-архитектура-данных-er-диаграмма). Эндпоинты — в разделе 6 README и в Swagger `/docs`.

## 6. Экраны (10 шт.)

| № | Экран | Файл | Назначение |
|---|---|---|---|
| 1 | Вход | `lib/screens/login_screen.dart` | email/пароль, показать пароль, ошибка сервера |
| 2 | Регистрация | `register_screen.dart` | 4 поля с валидацией |
| 3 | Главная | `dashboard_screen.dart` | XP, серия, уроки, быстрые переходы |
| 4 | Уроки | `lessons_screen.dart` | поиск, фильтр предмета, 3 сортировки |
| 5 | Теория урока | `lesson_screen.dart` | блоки теории, примеры, код |
| 6 | Личный словарь | `words_screen.dart` | список, поиск, фильтры, сортировка, удаление |
| 7 | Форма слова | `word_form_screen.dart` | создание / редактирование |
| 8 | IELTS Studio | `studio_screen.dart` | тесты по секциям, мои работы |
| 9 | Редактор IELTS | `editor_screen.dart` | черновик, завершение, удаление |
| 10 | Профиль | `profile_screen.dart` | аккаунт, достижения, выход |

Палитра сохранена из веб-версии (`lib/theme/app_theme.dart`): зелёный `#456C43`, фон `#F7F8FA`, карточка `#EAF0E3`, предупреждение `#FFF5D8`. Вайрфреймы и интерактивный прототип: [lab9/wireframes.svg](lab9/wireframes.svg), [lab9/prototype.html](lab9/prototype.html), схема: [lab9/architecture.png](lab9/architecture.png).
