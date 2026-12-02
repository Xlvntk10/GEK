import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:uuid/uuid.dart';
import '../models/models.dart';
import '../repositories/academy_repository.dart';
import '../services/api_client.dart';
import '../utils/validators.dart';

/// Учебная библиотека и IELTS Studio: загрузка, офлайн-кеш, черновики.
class StudyController extends ChangeNotifier {
  final AcademyRepository repository;
  StudySnapshot? snapshot;
  bool busy = false;
  bool offline = false;
  bool active = false;
  String? error;
  String? storageWarning;
  Timer? _timer;
  bool _disposed = false;
  StudyController(this.repository);

  /// Вызывается после входа: показывает кеш сразу, затем обновляет с сервера.
  Future<void> start() async {
    active = true;
    snapshot = repository.readCache();
    _timer ??= Timer.periodic(const Duration(seconds: 30), (_) {
      if (active && !busy) unawaited(refresh());
    });
    await refresh();
  }

  Future<void> refresh() async {
    if (busy || _disposed || !active) return;
    busy = true;
    error = null;
    _notify();
    try {
      snapshot = await repository.fetch();
      offline = false;
      await _persist();
    } on ApiFailure catch (e) {
      error = e.message;
      offline = e.network;
      if (e.status == 403) {
        snapshot = null;
        await repository.clearCache();
      }
    } catch (_) {
      error = 'Не удалось прочитать данные. Повторите загрузку.';
    } finally {
      busy = false;
      _notify();
    }
  }

  Future<void> _persist() async {
    try {
      storageWarning = await repository.store(snapshot!)
          ? null
          : 'Данные загружены, но кеш не сохранён. Проверьте свободное место.';
    } catch (_) {
      storageWarning = 'Локальное сохранение недоступно.';
    }
  }

  Future<T> _write<T>(Future<T> Function() action) async {
    if (busy) throw const ApiFailure('Дождитесь завершения операции.', 409);
    if (offline) {
      throw const ApiFailure('Для изменения данных подключитесь к серверу.');
    }
    busy = true;
    _notify();
    try {
      return await action();
    } on ApiFailure catch (e) {
      if (e.network) offline = true;
      rethrow;
    } finally {
      busy = false;
      _notify();
    }
  }

  Future<Json> create(String testId) => _write(() async {
    // Тот же UUID после неоднозначного тайм-аута, даже после перезапуска.
    final key = '${repository.cacheKey}.pending.$testId';
    final prefs = repository.cache.prefs;
    final requestId = prefs.getString(key) ?? const Uuid().v4();
    if (!await prefs.setString(key, requestId)) {
      throw const ApiFailure('Не удалось сохранить идентификатор операции.', 500);
    }
    final run = await repository.createRun(testId, requestId);
    _replaceRun(run);
    await _persist();
    await prefs.remove(key);
    return run;
  });

  Future<Json> save(
    Json run,
    String text,
    Json answers, {
    bool submit = false,
  }) => _write(() async {
    final validation = Validation.essay(
      text,
      submitting: submit && ['writing', 'speaking'].contains(run['section']),
    );
    if (validation != null) throw ApiFailure(validation, 422);
    final saved = await repository.saveRun(run, text, answers, submit: submit);
    _replaceRun(saved);
    await _persist();
    return saved;
  });

  Future<void> delete(Json run) => _write(() async {
    await repository.deleteRun(run);
    snapshot!.runs.removeWhere((r) => r['id'] == run['id']);
    await _persist();
  });

  void _replaceRun(Json run) {
    snapshot!.runs.removeWhere((r) => r['id'] == run['id']);
    snapshot!.runs.insert(0, run);
  }

  /// Выход: останавливаем обновления. Кеш библиотеки общий для устройства.
  void stop() {
    active = false;
    _timer?.cancel();
    _timer = null;
    error = null;
    _notify();
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    super.dispose();
  }
}
