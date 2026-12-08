import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

/// Поддельный FastAPI для unit- и widget-тестов: повторяет контракт
/// /api/mobile/auth/* и /api/words (включая 401/404/409/422), хранит данные в памяти.
class FakeBackend {
  bool online = true;
  final users = <String, Map<String, dynamic>>{};
  final tokens = <String, String>{}; // token -> email
  final words = <Map<String, dynamic>>[];
  final requests = <http.Request>[];
  int _nextWord = 1;
  int _nextUser = 1;

  late final MockClient client = MockClient(_handle);

  Future<http.Response> _handle(http.Request request) async {
    requests.add(request);
    if (!online) throw http.ClientException('offline');
    final path = request.url.path;
    final body = request.body.isEmpty ? <String, dynamic>{} : jsonDecode(request.body);
    final token = request.headers['Authorization']?.replaceFirst('Bearer ', '');
    final email = token == null ? null : tokens[token];
    if (token != null && email == null) return _json({'detail': 'Сессия закончилась. Войдите снова.'}, 401);
    final userId = email == null ? null : users[email]!['id'];

    switch ((request.method, path)) {
      case ('GET', '/api/auth/session'):
        return _json({'mode': 'local', 'user': null});
      case ('GET', '/api/dashboard'):
        return _json({'total_xp': 120, 'current_streak': 3, 'completed_lessons': 2,
          'level': 2, 'level_title': 'Практик', 'achievements': []});
      case ('GET', '/api/lessons'):
      case ('GET', '/api/ielts/tests'):
      case ('GET', '/api/ielts/history'):
        return _json([]);
      case ('POST', '/api/mobile/auth/register'):
        if (users.containsKey(body['email'])) {
          return _json({'detail': 'Аккаунт с таким email уже существует. Войдите.'}, 409);
        }
        users[body['email']] = {'id': _nextUser++, 'email': body['email'],
          'username': body['username'] ?? body['email'].split('@').first,
          'name': body['name'], 'password': body['password'], 'role': 'user'};
        return _token(body['email'], 201);
      case ('POST', '/api/mobile/auth/login'):
        final login = body['login'] ?? body['email'];
        final user = users[login] ??
            users.values.where((u) => u['username'] == login).firstOrNull;
        if (user == null || user['password'] != body['password']) {
          return _json({'detail': 'Неверный логин или пароль'}, 401);
        }
        return _token(user['email']);
      case ('GET', '/api/mobile/auth/me'):
        if (email == null) return _json({'detail': 'Войдите в аккаунт'}, 401);
        return _json(_public(users[email]!));
      case ('POST', '/api/mobile/auth/logout'):
        tokens.remove(token);
        return _json({'signed_out': true});
      case ('GET', '/api/words'):
        final q = request.url.queryParameters;
        var list = words.where((w) => w['owner_id'] == userId).toList();
        final search = (q['search'] ?? '').toLowerCase();
        list = list.where((w) => '${w['term']} ${w['translation']} ${w['example']}'
            .toLowerCase().contains(search)).toList();
        if (q['skill'] != null) list = list.where((w) => w['skill'] == q['skill']).toList();
        if (q['is_learned'] != null) {
          list = list.where((w) => '${w['is_learned']}' == q['is_learned']).toList();
        }
        final key = q['sort_by'] ?? 'created_at';
        list.sort((a, b) => Comparable.compare(a[key] as Comparable, b[key] as Comparable));
        if (q['order'] != 'asc') list = list.reversed.toList();
        return _json(list);
      case ('POST', '/api/words'):
        if ((body['term'] as String).trim().isEmpty) {
          return _json({'detail': [{'msg': 'term empty'}]}, 422);
        }
        if (words.any((w) => w['owner_id'] == userId && w['term'] == body['term'])) {
          return _json({'detail': 'Такое слово уже есть в словаре'}, 409);
        }
        final now = DateTime.utc(2026, 12, 1).add(Duration(minutes: _nextWord)).toIso8601String();
        final word = <String, dynamic>{...Map<String, dynamic>.from(body as Map), 'id': _nextWord++, 'owner_id': userId, 'created_at': now, 'updated_at': now};
        words.add(word);
        return _json(word, 201);
    }
    final match = RegExp(r'^/api/words/(\d+)$').firstMatch(path);
    if (match != null) {
      final id = int.parse(match.group(1)!);
      final index = words.indexWhere((w) => w['id'] == id && w['owner_id'] == userId);
      if (index < 0) return _json({'detail': 'Слово с id=$id не найдено'}, 404);
      if (request.method == 'PATCH') {
        words[index] = {...words[index], ...Map<String, dynamic>.from(body as Map)};
        return _json(words[index]);
      }
      if (request.method == 'DELETE') {
        words.removeAt(index);
        return _json({'id': id, 'deleted': true, 'message': 'ok'});
      }
    }
    return _json({'detail': 'Not Found'}, 404);
  }

  http.Response _token(String email, [int status = 200]) {
    final token = 'token-${tokens.length + 1}-$email';
    tokens[token] = email;
    return _json({'access_token': token, 'token_type': 'bearer',
      'expires_at': '2027-01-01T00:00:00Z', 'user': _public(users[email]!)}, status);
  }

  Map<String, dynamic> _public(Map<String, dynamic> u) =>
      {'id': u['id'], 'username': u['username'], 'email': u['email'],
       'name': u['name'], 'role': u['role'] ?? 'user'};

  http.Response _json(Object value, [int status = 200]) => http.Response.bytes(
    utf8.encode(jsonEncode(value)), status,
    headers: {'content-type': 'application/json; charset=utf-8'},
  );
}
