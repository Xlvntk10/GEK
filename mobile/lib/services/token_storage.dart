import 'package:flutter_secure_storage/flutter_secure_storage.dart';

/// Хранилище токена доступа. Токен никогда не кладётся в SharedPreferences.
abstract class TokenStorage {
  Future<String?> read();
  Future<void> write(String token);
  Future<void> clear();
}

/// Android Keystore / iOS Keychain через flutter_secure_storage.
class SecureTokenStorage implements TokenStorage {
  static const _key = 'academy.access_token';
  final FlutterSecureStorage _storage;
  const SecureTokenStorage([this._storage = const FlutterSecureStorage()]);

  @override
  Future<String?> read() => _storage.read(key: _key);
  @override
  Future<void> write(String token) => _storage.write(key: _key, value: token);
  @override
  Future<void> clear() => _storage.delete(key: _key);
}

/// Хранилище в памяти для unit- и widget-тестов.
class MemoryTokenStorage implements TokenStorage {
  String? token;
  MemoryTokenStorage([this.token]);
  @override
  Future<String?> read() async => token;
  @override
  Future<void> write(String value) async => token = value;
  @override
  Future<void> clear() async => token = null;
}
