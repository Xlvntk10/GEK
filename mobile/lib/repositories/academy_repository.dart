import 'dart:convert';
import '../models/models.dart';
import '../services/api_client.dart';
import '../services/cache_service.dart';

/// Учебная библиотека: уроки, IELTS-тесты и работы (черновики IELTS Studio).
class AcademyRepository {
  final ApiClient api;
  final CacheService cache;
  AcademyRepository(this.api, this.cache);

  String get baseUrl => api.baseUrl;
  String get cacheKey => 'academy.snapshot.v1.${Uri.encodeComponent(baseUrl)}';

  Future<dynamic> request(String path, [Json? body]) =>
      body == null ? api.get(path) : api.post(path, body);

  /// Учебная библиотека работает только с локальным профилем Academy AI.
  Future<void> checkLocalMode() async {
    final session = await api.get('/auth/session');
    if (session['mode'] != 'local') {
      throw const ApiFailure(
        'Этот клиент работает с локальным профилем Academy AI. Для облачного аккаунта используйте сайт.',
        403,
      );
    }
  }

  StudySnapshot? readCache() {
    final raw = cache.readJson(cacheKey);
    if (raw is! Map) return null;
    try {
      return StudySnapshot.fromJson(Map<String, dynamic>.from(raw));
    } catch (_) {
      return null;
    }
  }

  Future<bool> store(StudySnapshot value) =>
      cache.writeJson(cacheKey, jsonDecode(jsonEncode(value.toJson())));

  Future<void> clearCache() => cache.remove(cacheKey);

  Future<StudySnapshot> fetch() async {
    await checkLocalMode();
    final values = await Future.wait([
      api.get('/dashboard'),
      api.get('/lessons'),
      api.get('/ielts/tests'),
      api.get('/ielts/history', {'limit': '200'}),
    ]);
    final lessons = jsonList(values[1]);
    final tests = jsonList(values[2]);
    final lessonDetails = <String, Json>{};
    final testDetails = <String, Json>{};
    // Последовательная подгрузка не перегружает небольшой локальный API.
    for (final lesson in lessons) {
      final slug = lesson['slug'] as String;
      lessonDetails[slug] = Map<String, dynamic>.from(
        await api.get('/lessons/$slug'),
      );
    }
    for (final test in tests) {
      final id = test['id'] as String;
      testDetails[id] = Map<String, dynamic>.from(
        await api.get('/ielts/tests/$id'),
      );
    }
    return StudySnapshot(
      dashboard: Map<String, dynamic>.from(values[0]),
      lessons: lessons,
      tests: tests,
      runs: jsonList(values[3]),
      lessonDetails: lessonDetails,
      testDetails: testDetails,
      savedAt: DateTime.now(),
    );
  }

  Future<Json> createRun(String testId, String requestId) async =>
      Map<String, dynamic>.from(
        await api.post('/ielts/tests/$testId/runs', {'request_id': requestId}),
      );

  Future<Json> saveRun(
    Json run,
    String text,
    Json answers, {
    bool submit = false,
  }) async => Map<String, dynamic>.from(
    await api.post('/ielts/runs/${run['id']}/${submit ? 'submit' : 'save'}', {
      'revision': run['revision'],
      'text': text,
      'answers': answers,
      'mode': 'text',
    }),
  );

  Future<void> deleteRun(Json run) async {
    await api.post('/ielts/runs/${run['id']}/delete', {
      'revision': run['revision'],
    });
  }
}
