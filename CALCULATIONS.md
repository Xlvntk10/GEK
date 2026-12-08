# CALCULATIONS — автоматические расчёты показателей обучения

Все показатели вычисляются **на сервере в момент запроса** из записей базы данных (SQLite через SQLModel). Статических или «нарисованных» чисел нет: после каждого ответа, повторения слова, отметки задания или изменения слова следующий запрос возвращает новые значения, а клиент перерисовывает экран (динамическое обновление).

Общие формулы вынесены в чистые функции `app/services/learning_stats.py` — их используют API словаря, панель администратора и Dashboard. Unit-тест формул: `tests/lab8/test_admin.py::test_ad12_learning_formulas`; проверка на реальных данных: `tests/test_analytics.py::test_learning_calculations_follow_saved_answers`, `test_ad06`.

## 1. Что уже было в проекте (не дублировалось)

| Показатель | Где считается | Формула |
|---|---|---|
| Опыт (XP) за уроки | `app/services/analytics.py` | сумма **лучших** результатов по каждому уроку (повтор урока не накручивает XP) |
| Опыт за практику | там же | 10 XP за направление (english/python) в день, не больше |
| Уровень | там же | `level = 1 + ⌊XP / 100⌋`, прогресс уровня = `XP mod 100` |
| Серия дней (streak) | `analytics.streaks()` | число подряд идущих дней с активностью, заканчивающихся сегодня или вчера |
| Точность ответов | `analytics.accuracy()` | `correct / answers × 100`, округление до 0,1; нет ответов → «—» |
| Цели на день/неделю | `analytics.dashboard()` | сумма `actual_minutes` выполненных заданий плана за день/неделю против цели |
| Интервальное повторение слов | `app/routers/vocabulary.py` | верно → этап `box + 1` (макс. 5), интервал 1, 3, 7, 14, 30 дней; ошибка → этап 0, повтор завтра |
| Прогресс личного словаря в мобильном приложении | `mobile/lib/utils/filters.dart` → `wordStats()` | по локальной копии словаря (для офлайн-режима) |

## 2. Добавленные расчёты

Общая функция процента (`learning_stats.percent`):

```
percent(part, total) = round(part / total × 100, 1),   если total > 0
                       None (на экране «—»),            если total = 0
```

### 2.1. Прогресс по личному словарю — `GET /api/words/stats`

Для текущего пользователя (по Bearer-токену; без токена — общий демо-словарь):

```
total            = COUNT(studyword WHERE owner_id = user.id)
learned          = COUNT(... AND is_learned = 1)
remaining        = total − learned
learned_percent  = percent(learned, total)            (0 при пустом словаре)
average_difficulty = Σ difficulty / total              (сложность 1–5)
by_skill[s]      = total, learned, percent — отдельно для listening / reading / writing / speaking
by_level[l]      = то же для уровней A1…C2
```

Показывается на сайте на странице «Мой аккаунт» (`#me`).

### 2.2. Расчёт результатов обучения — поле `learning` в `GET /api/dashboard`

| Показатель | Формула | Источник данных |
|---|---|---|
| Прогресс курса, % | `percent(completed, available)`, где `completed` — уроки, завершённые хотя бы раз; `available` — опубликованные уроки; `remaining = available − completed` | `LessonRun`, `LessonContent`, `LessonMeta` |
| Правильные ответы, % | `correct_percent = percent(correct, answers)` | `Attempt` ⋈ `RunAnswer` |
| Неправильные ответы, % | `incorrect = answers − correct`; `incorrect_percent = percent(incorrect, answers)`; в сумме 100 % | там же |
| Изучено слов (SRS), % | слово изучено, когда дошло до последнего этапа `box = 5`; `learned_percent = percent(learned, total_cards)`; `remaining = total_cards − learned` | `VocabularyCard`, `VocabularyProgress` |
| Точность повторений | `percent(верных повторений, всех повторений)` | `VocabularyReview` |
| Успешность выполнения заданий плана | `success_percent = completed / (completed + overdue) × 100`; `overdue` — невыполненные задания с датой раньше сегодняшней. Будущие задания не учитываются: их ещё нельзя ни выполнить, ни провалить | `StudyTask` |

Показывается на сайте во вкладке «Прогресс» — блок «Расчёт результатов обучения».

### 2.3. Статистика для администратора — `GET /api/admin/stats`

| Показатель | Формула |
|---|---|
| Пользователи | `total`, `admins` (role = admin), `regular` (role = user), `active`, `blocked` (`is_active = 0`) |
| Новые за 7 дней | `COUNT(created_at ≥ now − 7 дней)` |
| Активность | `logged_in_last_7_days = COUNT(last_login_at ≥ now − 7 дней)`; `activity_percent = percent(logged_in_last_7_days, total)` |
| Активные сессии | `COUNT(authtoken WHERE expires_at > now)` |
| Слова всех пользователей | формулы 2.1 по всем личным словарям; `per_user = слов / пользователей` |
| Регистрации по дням | группировка `created_at` по дате за последние 14 дней |
| Самые активные | топ-5 по числу слов; для каждого `learned_percent = percent(learned, words)` |
| Список пользователей | для каждого: `words`, `learned`, `learned_percent` — одним SQL-запросом `GROUP BY owner_id` |

## 3. Пример расчёта (для отчёта)

Студент добавил 8 слов, 2 отметил выученными; ответил на 10 вопросов урока, 7 верно; в плане 3 задания выполнены, 1 просрочено.

* Изучено слов: 2 / 8 × 100 = **25,0 %**, осталось 6.
* Правильных ответов: 7 / 10 × 100 = **70,0 %**, неправильных: 3 / 10 × 100 = **30,0 %**.
* Успешность заданий: 3 / (3 + 1) × 100 = **75,0 %**.

## 4. Где проверено

| Проверка | Тест |
|---|---|
| Формулы, деление на 0 | `test_ad12_learning_formulas` |
| Статистика администратора из базы (50 % изученных у пользователя с 1 из 2 слов) | `test_ad06_admin_lists_users_and_statistics_from_database` |
| Показатели Dashboard меняются после ответов (1 неверный → `incorrect = 1`, проценты в сумме 100) | `test_learning_calculations_follow_saved_answers` |
| Отображение на сайте | `frontend/src/Auth.test.tsx` («профиль показывает расчёт прогресса словаря», «администратор видит статистику») |
| Мобильное приложение | `mobile/test/unit/models_filters_test.dart` (`wordStats`), `dashboard_test.dart` |
