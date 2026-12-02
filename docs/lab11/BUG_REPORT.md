# Academy AI Bug Report

| ID | Ошибка и шаги воспроизведения | Severity | Исправление | Повторная проверка |
|---|---|---|---|---|
| BUG01 | Flutter widget test: открыть «Уроки» при ширине 320 или 390 px. Поле сортировки выходит на 83/13 px за контейнер. | Medium | `isExpanded: true` для DropdownButtonFormField. | PASS: 320, 390, 600 px; журнал `evidence/flutter-tests-before-fix.txt` и `flutter-tests.txt`. |
| BUG02 | `flutter test` из пути с «Рабочий стол»: impellerc не находит include `flutter/runtime_effect.glsl`. | High, окружение | Короткий ASCII-путь `R:` к этой же папке, повторный pub get; wrapper `scripts/mobile.ps1`. | PASS: unit/widget tests выполнились. |
| BUG03 | Flutter 3.50 сообщает устаревший `package:flutter/material.dart`. | Low | Перенос импортов на официальный `material_ui`, зависимости закреплены lock-файлом. | PASS: повторный analyze без предупреждений. |
| BUG04 | Integration test использовал `await tester.testTextInput.hide()`, хотя метод возвращает void. | Medium | Удалён await; повторён анализ. | PASS: `flutter-analyze.txt`. |
| BUG05 | Android compileDebugKotlin не закрывает incremental cache на разных корнях C: и R:. | High, сборка | `kotlin.incremental=false` в Gradle properties. | Итог сборки фиксируется в `RESULTS.md` и `apk-build.txt`. |

Дополнительно устранены ограничения среды: отсутствующий Flutter установлен в `.tools/flutter`; NDK 28.2 и Android API 35/36 загружены из официального Google-репозитория и проверены по контрольным суммам. Это не дефекты бизнес-логики Academy AI. `flutter doctor` отдельно сообщает об отсутствии Android command-line tools и Windows C++ toolchain; Windows desktop не является целевой платформой этой работы.

В ходе работы не изменялись личные учебные результаты. API-тесты используют временные базы; демонстрационный сервер — отдельную копию через SQLite backup.
