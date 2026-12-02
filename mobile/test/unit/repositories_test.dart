import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:academy_ai_mobile/models/models.dart';
import 'package:academy_ai_mobile/services/api_client.dart';
import 'package:academy_ai_mobile/services/token_storage.dart';
import '../helpers/fake_backend.dart';
import '../helpers/test_app.dart';

void main() {
  test('ApiClient добавляет Bearer-токен и JSON-заголовки', () async {
    late http.Request seen;
    final api = ApiClient(
      MockClient((r) async {
        seen = r;
        return http.Response('[]', 200);
      }),
      'http://localhost:8017/',
      tokens: MemoryTokenStorage('secret-token'),
    );
    await api.get('/words', {'search': 'a b'});
    expect(seen.headers['Authorization'], 'Bearer secret-token');
    expect(seen.url.toString(), 'http://localhost:8017/api/words?search=a+b');
  });

  test('HTTP-ошибки не маскируются под офлайн, сеть — маскируется', () async {
    for (final code in [401, 404, 409, 422, 503]) {
      final api = ApiClient(
        MockClient((_) async => http.Response(jsonEncode({'detail': 'Server message'}), code)),
        'http://localhost',
      );
      await expectLater(
        api.get('/x'),
        throwsA(isA<ApiFailure>()
            .having((e) => e.status, 'status', code)
            .having((e) => e.network, 'network', false)
            .having((e) => e.message, 'message', 'Server message')),
      );
    }
    final offline = ApiClient(MockClient((_) => throw http.ClientException('down')), 'http://localhost');
    await expectLater(offline.get('/x'), throwsA(isA<ApiFailure>().having((e) => e.network, 'network', true)));
  });

  test('ошибки валидации 422 из Pydantic показываются по-человечески', () async {
    final api = ApiClient(
      MockClient((_) async => http.Response(jsonEncode({'detail': [{'msg': 'too short'}]}), 422)),
      'http://localhost',
    );
    await expectLater(api.post('/x', {}),
        throwsA(isA<ApiFailure>().having((e) => e.message, 'message', 'Проверьте данные: too short')));
  });

  test('регистрация сохраняет токен в защищённое хранилище, выход удаляет', () async {
    final app = await TestApp.create();
    expect(await app.auth.register('Аружан', 'A@Academy.kz', 'Ielts2026'), isTrue);
    expect(app.auth.user!.email, 'a@academy.kz');
    expect(app.tokens.token, isNotNull);
    final issued = app.tokens.token!;
    await app.auth.logout();
    expect(app.tokens.token, isNull);
    expect(app.backend.tokens.containsKey(issued), isFalse, reason: 'токен отозван на сервере');
    app.dispose();
  });

  test('неверный пароль: ошибка, токен не сохраняется', () async {
    final backend = FakeBackend();
    final app = await TestApp.create(backend: backend);
    await app.auth.register('A', 'a@academy.kz', 'Ielts2026');
    await app.auth.logout();
    expect(await app.auth.login('a@academy.kz', 'Wrong2026'), isFalse);
    expect(app.auth.error, 'Неверный email или пароль');
    expect(app.tokens.token, isNull);
    app.dispose();
  });

  test('restore: валидный токен — вход, отозванный — экран входа, офлайн — кеш профиля', () async {
    final backend = FakeBackend();
    final app = await TestApp.create(backend: backend);
    await app.auth.register('A', 'a@academy.kz', 'Ielts2026');
    await app.auth.restore();
    expect(app.auth.signedIn, isTrue);

    backend.online = false;
    await app.auth.restore();
    expect(app.auth.signedIn, isTrue);
    expect(app.auth.offline, isTrue);

    backend.online = true;
    backend.tokens.clear();
    await app.auth.restore();
    expect(app.auth.signedIn, isFalse);
    expect(app.tokens.token, isNull);
    app.dispose();
  });

  test('WordsController: CRUD через API и офлайн-копия', () async {
    final backend = FakeBackend();
    final app = await TestApp.create(backend: backend);
    await app.auth.register('A', 'a@academy.kz', 'Ielts2026');
    final c = app.words;
    await c.start(app.auth.user!.id);
    final created = await c.create(const Word(term: 'resilient', translation: 'устойчивый'));
    expect(c.words.single.term, 'resilient');
    await c.update(created, const Word(term: 'resilient', translation: 'жизнестойкий'));
    expect(backend.words.single['translation'], 'жизнестойкий');
    await expectLater(c.create(const Word(term: 'resilient', translation: 'x')),
        throwsA(isA<ApiFailure>().having((e) => e.status, 'status', 409)));

    backend.online = false;
    await c.load();
    expect(c.offline, isTrue);
    expect(c.words.single.translation, 'жизнестойкий', reason: 'показана сохранённая копия');
    await expectLater(c.delete(c.words.single), throwsA(isA<ApiFailure>()));
    expect(backend.words, hasLength(1), reason: 'офлайн ничего не удалено');

    backend.online = true;
    await c.load();
    expect(c.offline, isFalse);
    await c.delete(c.words.single);
    expect(c.words, isEmpty);
    expect(backend.words, isEmpty);
    app.dispose();
  });

  test('ответ 401 на словарь завершает сессию', () async {
    final backend = FakeBackend();
    final app = await TestApp.create(backend: backend);
    await app.auth.register('A', 'a@academy.kz', 'Ielts2026');
    backend.tokens.clear();
    await app.words.start(app.auth.user!.id);
    await pumpEventQueue();
    expect(app.auth.signedIn, isFalse);
    expect(app.auth.error, 'Сессия завершилась. Войдите снова.');
    app.dispose();
  });

  test('офлайн: учебная библиотека восстанавливается из кеша, затем обновляется', () async {
    final backend = FakeBackend()..online = false;
    final app = await TestApp.create(backend: backend);
    await app.study.repository.store(StudySnapshot(
      dashboard: {'total_xp': 40}, lessons: [], tests: [], runs: [],
      lessonDetails: {}, testDetails: {}, savedAt: DateTime.utc(2026, 11, 26)));
    await app.study.start();
    expect(app.study.offline, isTrue);
    expect(app.study.snapshot!.dashboard['total_xp'], 40);
    backend.online = true;
    await app.study.refresh();
    expect(app.study.offline, isFalse);
    expect(app.study.snapshot!.dashboard['total_xp'], 120);
    app.dispose();
  });
}
