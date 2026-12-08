import 'dart:async';
import 'package:flutter/foundation.dart';
import '../models/models.dart';
import '../repositories/words_repository.dart';
import '../services/api_client.dart';
import '../utils/filters.dart';

/// Состояние экрана «Личный словарь»: загрузка, фильтры, CRUD и офлайн-режим.
class WordsController extends ChangeNotifier {
  final WordsRepository repository;
  final void Function()? onUnauthorized;
  WordsController(this.repository, {this.onUnauthorized});

  int? userId;
  List<Word> words = [];
  List<Word> _offlineSource = [];
  WordQuery query = const WordQuery();
  bool loading = false;
  bool busy = false;
  bool offline = false;
  String? error;
  Timer? _debounce;
  bool _disposed = false;

  /// Сводка по всему словарю (последняя полная загрузка без фильтров).
  WordStats get stats => wordStats(_offlineSource);

  Future<void> start(int user) async {
    userId = user;
    _offlineSource = repository.readCache(user) ?? [];
    words = filterWords(_offlineSource, query);
    await load();
  }

  Future<void> load() async {
    final user = userId;
    if (user == null || _disposed) return;
    loading = true;
    error = null;
    _notify();
    try {
      words = await repository.list(query);
      offline = false;
      if (query.isDefault) {
        _offlineSource = words;
        await repository.store(user, words);
      }
    } on ApiFailure catch (e) {
      _handle(e);
      if (e.network) words = filterWords(_offlineSource, query);
    } finally {
      loading = false;
      _notify();
    }
  }

  /// Поиск с задержкой 350 мс, чтобы не слать запрос на каждую букву.
  void search(String value) {
    query = query.copyWith(search: value);
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 350), load);
  }

  Future<void> applyQuery(WordQuery value) {
    query = value;
    return load();
  }

  Future<Word> create(Word word) => _write(() async {
    final created = await repository.create(word);
    await load();
    return created;
  });

  Future<Word> update(Word original, Word changed) => _write(() async {
    final changes = changed.changesFrom(original);
    if (changes.isEmpty) return original;
    final saved = await repository.update(original.id!, changes);
    await load();
    return saved;
  });

  Future<Word> toggleLearned(Word word) =>
      update(word, word.copyWith(isLearned: !word.isLearned));

  Future<void> delete(Word word) => _write(() async {
    await repository.delete(word.id!);
    words.removeWhere((w) => w.id == word.id);
    _offlineSource.removeWhere((w) => w.id == word.id);
    await repository.store(userId!, _offlineSource);
    await load();
  });

  Future<T> _write<T>(Future<T> Function() action) async {
    if (offline) {
      throw const ApiFailure(
        'Офлайн-режим: изменения доступны после подключения к серверу.',
      );
    }
    if (busy) throw const ApiFailure('Дождитесь завершения операции.', 409);
    busy = true;
    _notify();
    try {
      return await action();
    } on ApiFailure catch (e) {
      _handle(e);
      rethrow;
    } finally {
      busy = false;
      _notify();
    }
  }

  void _handle(ApiFailure e) {
    if (e.network) {
      offline = true;
      error = null;
    } else {
      error = e.message;
    }
    if (e.unauthorized) onUnauthorized?.call();
  }

  void clear() {
    userId = null;
    words = [];
    _offlineSource = [];
    query = const WordQuery();
    offline = false;
    error = null;
    _notify();
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    _debounce?.cancel();
    super.dispose();
  }
}
