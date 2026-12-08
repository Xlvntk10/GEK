import '../models/models.dart';
import '../services/api_client.dart';
import '../services/cache_service.dart';

/// Регистрация, вход, восстановление сессии и выход через FastAPI.
class AuthRepository {
  final ApiClient api;
  final CacheService cache;
  AuthRepository(this.api, this.cache);

  String get _userKey => 'academy.user.${Uri.encodeComponent(api.baseUrl)}';

  Future<AppUser> register(
    String name,
    String email,
    String password, {
    String username = '',
  }) => _signIn('/mobile/auth/register', {
    'name': name.trim(),
    'email': email.trim().toLowerCase(),
    if (username.trim().isNotEmpty) 'username': username.trim().toLowerCase(),
    'password': password,
  });

  /// Вход по логину или email (поле login на сервере).
  Future<AppUser> login(String login, String password) =>
      _signIn('/mobile/auth/login', {
        'login': login.trim().toLowerCase(),
        'password': password,
      });

  Future<AppUser> _signIn(String path, Json body) async {
    final result = Map<String, dynamic>.from(await api.post(path, body));
    await api.tokens.write(result['access_token'] as String);
    final user = AppUser.fromJson(Map<String, dynamic>.from(result['user']));
    await cache.writeJson(_userKey, user.toJson());
    return user;
  }

  /// null — нужно войти. Сетевая ошибка — работаем офлайн с сохранённым профилем.
  Future<({AppUser? user, bool offline})> restore() async {
    if (await api.tokens.read() == null) return (user: null, offline: false);
    try {
      final user = AppUser.fromJson(
        Map<String, dynamic>.from(await api.get('/mobile/auth/me')),
      );
      await cache.writeJson(_userKey, user.toJson());
      return (user: user, offline: false);
    } on ApiFailure catch (e) {
      if (e.network) {
        final cached = cache.readJson(_userKey);
        if (cached is Map) {
          return (
            user: AppUser.fromJson(Map<String, dynamic>.from(cached)),
            offline: true,
          );
        }
        rethrow;
      }
      if (e.unauthorized) {
        await clearLocal();
        return (user: null, offline: false);
      }
      rethrow;
    }
  }

  /// Токен отзывается на сервере; локально удаляется даже без сети.
  Future<void> logout() async {
    try {
      await api.post('/mobile/auth/logout');
    } on ApiFailure {
      // Сервер недоступен или токен уже недействителен — всё равно выходим.
    } finally {
      await clearLocal();
    }
  }

  Future<void> clearLocal() async {
    await api.tokens.clear();
    await cache.remove(_userKey);
  }
}
