import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:academy_ai_mobile/data/academy_repository.dart';
import 'package:academy_ai_mobile/domain/models.dart';
import 'package:academy_ai_mobile/domain/study_controller.dart';

StudySnapshot sample() => StudySnapshot(
  dashboard: {'total_xp': 40},
  lessons: [
    {
      'title': 'Python lists',
      'summary': 'Collections',
      'topic': 'lists',
      'subject': 'python',
      'position': 2,
      'duration_minutes': 20,
    },
    {
      'title': 'English basics',
      'summary': 'Grammar',
      'topic': 'verbs',
      'subject': 'english',
      'position': 1,
      'duration_minutes': 10,
    },
  ],
  tests: [],
  runs: [],
  lessonDetails: {},
  testDetails: {},
  savedAt: DateTime.utc(2026, 11, 26),
);

void main() {
  test('profile rejects blank and overly long names', () {
    expect(Validation.name('  '), isNotNull);
    expect(Validation.name('x' * 41), isNotNull);
    expect(Validation.name('Аружан'), isNull);
  });
  test('API configuration accepts only an HTTP origin without credentials', () {
    for (final value in [
      'ftp://host',
      'abc',
      'https://u:p@host',
      'http://host/api',
      'http://host?q=1',
    ]) {
      expect(Validation.apiUrl(value), isNotNull);
    }
    expect(Validation.apiUrl('http://10.0.2.2:8017'), isNull);
  });
  test('essay validates blank submission and maximum length', () {
    expect(Validation.essay(' ', submitting: true), isNotNull);
    expect(Validation.essay(''), isNull);
    expect(Validation.essay('a' * 20000), isNull);
    expect(Validation.essay('a' * 20001), isNotNull);
  });
  test('answer validates invalid option and text length', () {
    expect(Validation.answer('C', ['A', 'B']), isNotNull);
    expect(Validation.answer('A', ['A', 'B']), isNull);
    expect(Validation.answer('x' * 501, []), isNotNull);
  });
  test(
    'search, filter and sorting operate together without mutating source',
    () {
      final lessons = sample().lessons;
      expect(
        filterLessons(lessons, 'GRAMMAR', 'english', 'title').single['title'],
        'English basics',
      );
      expect(
        filterLessons(lessons, '', 'all', 'duration').first['duration_minutes'],
        10,
      );
      expect(filterLessons(lessons, 'unknown', 'all', 'title'), isEmpty);
      expect(lessons.first['title'], 'Python lists');
    },
  );
  test('JSON cache preserves all data and isolates API servers', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final r = AcademyRepository(http.Client(), prefs, 'http://localhost:8017');
    expect(await r.store(sample()), isTrue);
    final restarted = AcademyRepository(http.Client(), prefs, r.baseUrl);
    expect(restarted.readCache()!.toJson(), sample().toJson());
    final other = AcademyRepository(
      http.Client(),
      prefs,
      'http://localhost:8018',
    );
    expect(other.readCache(), isNull);
    r.close();
    restarted.close();
    other.close();
  });
  test('corrupt cache is ignored without crashing', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final r = AcademyRepository(http.Client(), prefs, 'http://localhost');
    await prefs.setString(r.cacheKey, 'broken');
    expect(r.readCache(), isNull);
    r.close();
  });
  test(
    'HTTP conflict and validation errors never masquerade as offline',
    () async {
      SharedPreferences.setMockInitialValues({});
      final prefs = await SharedPreferences.getInstance();
      for (final code in [401, 409, 422, 503]) {
        final r = AcademyRepository(
          MockClient(
            (_) async =>
                http.Response(jsonEncode({'detail': 'Server message'}), code),
          ),
          prefs,
          'http://localhost',
        );
        await expectLater(
          r.request('/test'),
          throwsA(
            isA<ApiFailure>()
                .having((e) => e.status, 'status', code)
                .having((e) => e.network, 'network', false),
          ),
        );
        r.close();
      }
    },
  );
  test(
    'network failure restores persistent snapshot and refresh recovers',
    () async {
      SharedPreferences.setMockInitialValues({
        'academy.selected': true,
        'academy.name': 'Test',
      });
      final prefs = await SharedPreferences.getInstance();
      bool connected = false;
      final r = AcademyRepository(
        MockClient((req) async {
          if (!connected) throw http.ClientException('offline');
          return http.Response(
            jsonEncode(switch (req.url.path) {
              '/api/auth/session' => {'mode': 'local', 'user': null},
              '/api/dashboard' => {'total_xp': 50},
              _ => [],
            }),
            200,
          );
        }),
        prefs,
        'http://localhost',
      );
      await r.store(sample());
      final c = StudyController(r);
      await c.initialize();
      expect(c.offline, isTrue);
      expect(c.snapshot!.dashboard['total_xp'], 40);
      connected = true;
      await c.refresh();
      expect(c.offline, isFalse);
      expect(c.snapshot!.dashboard['total_xp'], 50);
      c.dispose();
    },
  );
  test('cloud server cannot silently reuse local profile cache', () async {
    SharedPreferences.setMockInitialValues({'academy.selected': true});
    final prefs = await SharedPreferences.getInstance();
    final r = AcademyRepository(
      MockClient((_) async => http.Response('{"mode":"supabase"}', 200)),
      prefs,
      'http://localhost',
    );
    await r.store(sample());
    final c = StudyController(r);
    await c.initialize();
    expect(c.selected, isFalse);
    expect(c.snapshot, isNull);
    expect(r.readCache(), isNull);
    c.dispose();
  });
  test('ambiguous create retries retain the idempotency key', () async {
    SharedPreferences.setMockInitialValues({});
    final prefs = await SharedPreferences.getInstance();
    final ids = <String>[];
    final r = AcademyRepository(
      MockClient((req) async {
        final body = jsonDecode(req.body);
        ids.add(body['request_id']);
        if (ids.length == 1) throw http.ClientException('response lost');
        return http.Response(
          jsonEncode({'id': body['request_id'], 'test_id': 'writing-task2'}),
          200,
        );
      }),
      prefs,
      'http://localhost',
    );
    final c = StudyController(r)..snapshot = sample();
    await expectLater(c.create('writing-task2'), throwsA(isA<ApiFailure>()));
    c.offline = false;
    await c.create('writing-task2');
    expect(ids.toSet().length, 1);
    expect(c.snapshot!.runs.length, 1);
    c.dispose();
  });
}
