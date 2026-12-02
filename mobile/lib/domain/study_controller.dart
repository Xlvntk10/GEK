import 'dart:async';
import 'package:flutter/foundation.dart';
import 'package:uuid/uuid.dart';
import '../data/academy_repository.dart';
import 'models.dart';

class StudyController extends ChangeNotifier {
  final AcademyRepository repository;
  StudySnapshot? snapshot;
  bool busy = false;
  bool offline = false;
  String? error;
  String? storageWarning;
  bool selected = false;
  String name = '';
  Timer? _timer;
  bool _disposed = false;
  StudyController(this.repository);

  Future<void> initialize() async {
    name = repository.prefs.getString('academy.name') ?? '';
    selected = repository.prefs.getBool('academy.selected') ?? false;
    snapshot = repository.readCache();
    if (selected) await refresh();
    _timer = Timer.periodic(const Duration(seconds: 30), (_) {
      if (selected && !busy) unawaited(refresh());
    });
  }

  Future<void> select(String value) async {
    final validation = Validation.name(value);
    if (validation != null) throw ApiFailure(validation, 422);
    name = value.trim();
    if (!await repository.prefs.setString('academy.name', name) ||
        !await repository.prefs.setBool('academy.selected', true)) {
      throw const ApiFailure(
        'Не удалось сохранить профиль на устройстве.',
        500,
      );
    }
    selected = true;
    await refresh();
  }

  Future<void> refresh() async {
    if (busy || _disposed) return;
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
      if (e.status == 401 || e.status == 403) {
        selected = false;
        snapshot = null;
        await repository.prefs.remove(repository.cacheKey);
        await repository.prefs.setBool('academy.selected', false);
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
    // Keep the same UUID after an ambiguous timeout, including after restart.
    final key = '${repository.cacheKey}.pending.$testId';
    final requestId = repository.prefs.getString(key) ?? const Uuid().v4();
    if (!await repository.prefs.setString(key, requestId)) {
      throw const ApiFailure(
        'Не удалось сохранить идентификатор операции.',
        500,
      );
    }
    final run = await repository.createRun(testId, requestId);
    _replaceRun(run);
    await _persist();
    await repository.prefs.remove(key);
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

  Future<void> signOut() async {
    selected = false;
    await repository.prefs.setBool('academy.selected', false);
    _notify();
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _timer?.cancel();
    repository.close();
    super.dispose();
  }
}
