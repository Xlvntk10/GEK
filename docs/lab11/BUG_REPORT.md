# Academy AI — Bug Report

Формат: шаги воспроизведения → фактический результат → ожидаемый → исправление → повторная проверка.
BUG01–BUG05 найдены в первой версии ЛР 11, BUG06–BUG09 — при доработке (декабрь 2026).

| ID | Ошибка и шаги воспроизведения | Severity | Исправление | Повторная проверка |
|---|---|---|---|---|
| BUG01 | Flutter widget test: открыть «Уроки» при ширине 320 или 390 px. Поле сортировки выходит на 83/13 px за контейнер. | Medium | `isExpanded: true` для DropdownButtonFormField. | PASS: 320, 390, 600 px (`auth_flow_test.dart`, навигация по 5 разделам). |
| BUG02 | `flutter test` из пути с «Рабочий стол»: impellerc не находит include `flutter/runtime_effect.glsl`. | High, окружение | Короткий ASCII-путь `R:` к этой же папке (`subst`), wrapper `scripts/mobile.ps1`. | PASS: unit/widget tests выполняются. |
| BUG03 | Flutter 3.50 сообщает устаревший `package:flutter/material.dart`. | Low | Импорты перенесены на `material_ui`. | PASS: `flutter analyze` — No issues found. |
| BUG04 | Integration test использовал `await tester.testTextInput.hide()`, хотя метод возвращает void. | Medium | Удалён `await`. | PASS: analyze. |
| BUG05 | Android compileDebugKotlin не закрывает incremental cache на разных корнях C: и R:. | High, сборка | `kotlin.incremental=false` в Gradle properties. | PASS: APK собирается, журнал `evidence/apk-build.txt` (ранее ссылка указывала на несуществующий RESULTS.md — исправлено). |
| BUG06 | Форма нового слова на маленьком экране: прокрутить вниз и нажать «Добавить слово» с пустым полем «Слово». Ошибка не показывалась, запрос уходил на сервер и возвращался 422. Причина: `Form` внутри `ListView` — поля за пределами экрана удаляются из дерева и не участвуют в `validate()`. Найдено widget-тестом `words_screen_test.dart`. | Medium | Формы (`word_form_screen.dart`, `editor_screen.dart`) переведены на `formPage` (`SingleChildScrollView` + `Column`), все поля живут постоянно. | PASS: тест «создание слова: валидация формы» видит «Введите слово» и «Введите перевод». |
| BUG07 | API: `POST /api/words` дважды с одинаковым `term` без токена → оба 201, дубликаты в общем словаре. Причина: `UNIQUE(owner_id, term)` в SQLite не срабатывает, когда `owner_id = NULL`. Найдено `test_duplicate_term_returns_409`. | Medium | Явная проверка дубликата без учёта регистра в `words.py:save()` → 409. | PASS: `pytest tests/test_api.py` — 24 passed. |
| BUG08 | Integration test на эмуляторе: `tester.testTextInput.hide()` падает с assertion `isRegistered` (на реальном устройстве используется системная клавиатура, а не тестовый ввод). | Low, тест | Заменено на `FocusManager.instance.primaryFocus?.unfocus()`. | PASS: сценарий прошёл дальше регистрации. |
| BUG09 | Integration test: проверка офлайн-режима сразу после открытия экрана давала `offline == false`, потому что загрузка запускается асинхронно в `initState`. | Low, тест | Ожидание состояния «загрузка завершилась сетевой ошибкой» перед проверкой. | См. `evidence/flutter-integration.txt`. |

Учебные данные пользователя не изменялись: API-тесты используют временные базы, демонстрационный сервер — копию `.test-artifacts/mobile-labs/` (SQLite backup).
