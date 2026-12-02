# Academy AI — мобильное приложение (Flutter)

Клиент Academy AI для Android: вход и регистрация, личный словарь IELTS (полный CRUD), библиотека уроков, IELTS Studio и профиль. Работает только через REST API FastAPI.

## Структура

```
lib/
  main.dart, app.dart
  models/  services/  repositories/  providers/  screens/  widgets/  utils/  theme/
test/
  unit/  widget/  helpers/
integration_test/app_test.dart     # сквозной тест на эмуляторе
test_driver/integration_test.dart  # сохраняет скриншоты в docs/lab11/screenshots
```

Подробное описание — [docs/LAB_10.md](../docs/LAB_10.md), тестирование — [docs/LAB_11.md](../docs/LAB_11.md).

## Команды (из корня проекта, PowerShell)

Путь «Рабочий стол» содержит кириллицу и пробел, поэтому `scripts/mobile.ps1` сначала подключает проект как диск `R:`.

```powershell
.\.venv\Scripts\python -m scripts.mobile_lab_server --port 8027   # API на копии баз (.test-artifacts/mobile-labs)
powershell -File scripts\mobile.ps1 -Action analyze
powershell -File scripts\mobile.ps1 -Action test
powershell -File scripts\mobile.ps1 -Action integration -ApiBaseUrl http://10.0.2.2:8027
powershell -File scripts\mobile.ps1 -Action build -ApiBaseUrl http://10.0.2.2:8027
powershell -File scripts\mobile.ps1 -Action run -ApiBaseUrl http://10.0.2.2:8027
```

`10.0.2.2` — адрес компьютера изнутри Android-эмулятора. Для телефона в той же Wi-Fi сети укажите IP компьютера и запустите сервер на `0.0.0.0`.

## Безопасность

* Токен доступа хранится только в `flutter_secure_storage` (Android Keystore).
* Пароль не хранится на устройстве; на сервере — только хеш scrypt.
* Выход отзывает токен на сервере и удаляет его с устройства.
