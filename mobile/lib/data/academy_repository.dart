import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import '../domain/models.dart';

class ApiFailure implements Exception {
  final String message;
  final int? status;
  const ApiFailure(this.message, [this.status]);
  bool get network => status == null;
  @override
  String toString() => message;
}

class AcademyRepository {
  final http.Client client;
  final SharedPreferences prefs;
  final String baseUrl;
  AcademyRepository(this.client, this.prefs, String base)
    : baseUrl = base.replaceFirst(RegExp(r'/$'), '');
  String get cacheKey => 'academy.snapshot.v1.${Uri.encodeComponent(baseUrl)}';

  Future<dynamic> request(String path, [Json? body]) async {
    final configurationError = Validation.apiUrl(baseUrl);
    if (configurationError != null) {
      throw ApiFailure(configurationError, 422);
    }
    try {
      final uri = Uri.parse('$baseUrl/api$path');
      final response =
          await (body == null
                  ? client.get(uri)
                  : client.post(
                      uri,
                      headers: {'Content-Type': 'application/json'},
                      body: jsonEncode(body),
                    ))
              .timeout(const Duration(seconds: 12));
      dynamic value;
      try {
        value = jsonDecode(utf8.decode(response.bodyBytes));
      } catch (_) {
        throw ApiFailure('Сервер вернул непонятный ответ', response.statusCode);
      }
      if (response.statusCode < 200 || response.statusCode >= 300) {
        final detail = value is Map ? value['detail'] : null;
        throw ApiFailure(
          detail is String
              ? detail
              : switch (response.statusCode) {
                  401 => 'Сессия завершилась. Войдите снова.',
                  409 =>
                    'Работа изменилась. Скопируйте текст и откройте её заново.',
                  422 => 'Проверьте введённые данные.',
                  _ =>
                    'Ошибка сервера (${response.statusCode}). Повторите позже.',
                },
          response.statusCode,
        );
      }
      return value;
    } on TimeoutException {
      throw const ApiFailure('Сервер не отвечает. Доступна сохранённая копия.');
    } on http.ClientException {
      throw const ApiFailure(
        'Нет связи с сервером. Доступна сохранённая копия.',
      );
    }
  }

  Future<void> checkLocalMode() async {
    final session = await request('/auth/session');
    if (session['mode'] != 'local') {
      throw const ApiFailure(
        'Этот клиент работает с локальным профилем Academy AI. Для облачного аккаунта используйте сайт.',
        403,
      );
    }
  }

  StudySnapshot? readCache() {
    final raw = prefs.getString(cacheKey);
    if (raw == null) return null;
    try {
      return StudySnapshot.fromJson(jsonDecode(raw));
    } catch (_) {
      return null;
    }
  }

  Future<bool> store(StudySnapshot value) =>
      prefs.setString(cacheKey, jsonEncode(value.toJson()));

  Future<StudySnapshot> fetch() async {
    await checkLocalMode();
    final values = await Future.wait([
      request('/dashboard'),
      request('/lessons'),
      request('/ielts/tests'),
      request('/ielts/history?limit=200'),
    ]);
    final lessons = jsonList(values[1]);
    final tests = jsonList(values[2]);
    final lessonDetails = <String, Json>{};
    final testDetails = <String, Json>{};
    // Bounded sequential prefetch keeps the small local API responsive.
    for (final lesson in lessons) {
      final slug = lesson['slug'] as String;
      lessonDetails[slug] = Map<String, dynamic>.from(
        await request('/lessons/$slug'),
      );
    }
    for (final test in tests) {
      final id = test['id'] as String;
      testDetails[id] = Map<String, dynamic>.from(
        await request('/ielts/tests/$id'),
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
        await request('/ielts/tests/$testId/runs', {'request_id': requestId}),
      );
  Future<Json> saveRun(
    Json run,
    String text,
    Json answers, {
    bool submit = false,
  }) async => Map<String, dynamic>.from(
    await request('/ielts/runs/${run['id']}/${submit ? 'submit' : 'save'}', {
      'revision': run['revision'],
      'text': text,
      'answers': answers,
      'mode': 'text',
    }),
  );
  Future<void> deleteRun(Json run) async {
    await request('/ielts/runs/${run['id']}/delete', {
      'revision': run['revision'],
    });
  }

  void close() => client.close();
}
