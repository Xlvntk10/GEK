import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';

/// JSON-кеш для офлайн-режима (не для секретов — токен хранится в TokenStorage).
class CacheService {
  final SharedPreferences prefs;
  const CacheService(this.prefs);

  dynamic readJson(String key) {
    final raw = prefs.getString(key);
    if (raw == null) return null;
    try {
      return jsonDecode(raw);
    } catch (_) {
      return null; // повреждённый кеш игнорируется, а не роняет приложение
    }
  }

  Future<bool> writeJson(String key, Object? value) async {
    try {
      return await prefs.setString(key, jsonEncode(value));
    } catch (_) {
      return false;
    }
  }

  Future<void> remove(String key) => prefs.remove(key);

  Future<void> removePrefix(String prefix) async {
    for (final key in prefs.getKeys().where((k) => k.startsWith(prefix))) {
      await prefs.remove(key);
    }
  }
}
