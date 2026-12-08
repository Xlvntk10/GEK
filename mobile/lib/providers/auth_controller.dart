import 'package:flutter/foundation.dart';
import '../models/models.dart';
import '../repositories/auth_repository.dart';
import '../services/api_client.dart';

enum AuthStatus { unknown, signedOut, signedIn }

/// Состояние авторизации для всего приложения.
class AuthController extends ChangeNotifier {
  final AuthRepository repository;
  AuthController(this.repository);

  AuthStatus status = AuthStatus.unknown;
  AppUser? user;
  bool busy = false;
  bool offline = false;
  String? error;
  bool _disposed = false;

  bool get signedIn => status == AuthStatus.signedIn;

  Future<void> restore() async {
    try {
      final result = await repository.restore();
      user = result.user;
      offline = result.offline;
      status = user == null ? AuthStatus.signedOut : AuthStatus.signedIn;
    } on ApiFailure catch (e) {
      error = e.message;
      status = AuthStatus.signedOut;
    }
    _notify();
  }

  Future<bool> login(String login, String password) =>
      _run(() => repository.login(login, password));

  Future<bool> register(
    String name,
    String email,
    String password, {
    String username = '',
  }) => _run(
    () => repository.register(name, email, password, username: username),
  );

  Future<bool> _run(Future<AppUser> Function() action) async {
    if (busy) return false;
    busy = true;
    error = null;
    _notify();
    try {
      user = await action();
      offline = false;
      status = AuthStatus.signedIn;
      return true;
    } on ApiFailure catch (e) {
      error = e.message;
      return false;
    } finally {
      busy = false;
      _notify();
    }
  }

  Future<void> logout() async {
    busy = true;
    _notify();
    await repository.logout();
    user = null;
    status = AuthStatus.signedOut;
    busy = false;
    _notify();
  }

  /// Сервер ответил 401 на любой запрос — токен больше недействителен.
  Future<void> sessionExpired() async {
    await repository.clearLocal();
    user = null;
    status = AuthStatus.signedOut;
    error = 'Сессия завершилась. Войдите снова.';
    _notify();
  }

  void clearError() {
    error = null;
    _notify();
  }

  void _notify() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
