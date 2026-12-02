# Academy AI Mobile

Flutter-клиент существующей учебной системы: английский, Python, IELTS. Использует тот же FastAPI и ту же SQLite-базу, что React-сайт. Режим — локальный учебный профиль. Выбор имени меняет обращение на устройстве, а не аккаунт или базу.

## Возможности

- Семь экранов: выбор профиля, главная, библиотека, теория, IELTS Studio, редактор/результат, профиль.
- IELTS CRUD, завершение работы, подтверждение удаления, защита revision и идемпотентный Create.
- Поиск, фильтры, сортировка, валидация, пустые состояния, сообщения и индикаторы.
- Постоянный кеш теории, заданий, прогресса и последних 200 работ; офлайн-чтение и обновление после восстановления связи.
- Reading и Listening с проверкой сервером; Listening использует транскрипт, Speaking — текстовый ответ.

Облачный вход, запись голоса, полный план, словарь и упражнения уроков остаются в веб-версии. Офлайн-запись не ставится в очередь. Несохранённый текст остаётся только в памяти редактора; перед закрытием приложения используйте «Сохранить черновик».

## Запуск на этом компьютере

1. В корне проекта запустите `Start Academy AI.cmd`. Сервер работает на `127.0.0.1:8017` с `.local-study/profile.db`.
2. Запустите Pixel 7 Pro в Android Studio Device Manager.
3. Из корня проекта:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mobile.ps1 -Action run
```

Скрипт использует `.tools/flutter`. Для обхода ошибки shader compiler в кириллическом пути он создаёт `R:` как короткий путь к этой же папке. Существующий чужой диск `R:` не изменяется. После остановки Flutter отображение можно убрать: `subst R: /d`.

## Обычное Flutter-окружение

Проверены Flutter 3.50.1 и Dart 3.14.0. Сохранён `pubspec.lock`. Android: API 36, NDK 28.2.13676358, Gradle 9.6.0, AGP 9.4.1; зависимостям также нужен API 35. Java берётся из Android Studio.

```powershell
cd mobile
flutter doctor
flutter pub get
flutter analyze
flutter test
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8017
flutter build apk --debug --dart-define=API_BASE_URL=http://10.0.2.2:8017
```

`10.0.2.2` внутри Android Emulator ведёт к loopback компьютера. HTTP разрешён только debug manifest. Для физического устройства нужен доступный адрес компьютера; этот сценарий не проверен. Для release нужны HTTPS и собственная подпись. APK: `build/app/outputs/flutter-apk/app-debug.apk` после успешной сборки.

## Изолированная демонстрация

Терминал 1, корень:

```powershell
.\.venv\Scripts\python.exe -m scripts.mobile_lab_server
```

Создаётся `.test-artifacts/mobile-labs/profile.db` через SQLite backup. Повторный запуск не сбрасывает копию. Сайт `http://127.0.0.1:8027` использует эту же тестовую базу. Терминал 2:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/mobile.ps1 -Action run -ApiBaseUrl http://10.0.2.2:8027
powershell -ExecutionPolicy Bypass -File scripts/mobile.ps1 -Action integration -ApiBaseUrl http://10.0.2.2:8027
```

Integration driver сохраняет настоящие снимки Android в `docs/lab11/screenshots`. Запускайте integration только против тестового сервера: сценарий создаёт и удаляет работу. При недоступном API тест падает, а не подставляет данные.

## Архитектура

`presentation/app.dart` → `domain/study_controller.dart` → `data/academy_repository.dart` → существующий `/api`.
`domain/models.dart` содержит snapshot и правила. Кеш SharedPreferences разделён по URL сервера. API задаётся через `--dart-define`; ключей и паролей в коде нет.

Обновление выполняется вручную, каждые 30 секунд при открытом приложении и при возвращении в активное состояние. Веб-страницу можно обновить или повторно открыть IELTS Studio. Это общий сервер, а не перенос локальной SQLite в Supabase.

Результаты: `../docs/lab11/RESULTS.md`. Отчёты: `../docs/lab9/Lab_9.docx`, `../docs/lab10/Lab_10.docx`, `../docs/lab11/Lab_11.docx`.
