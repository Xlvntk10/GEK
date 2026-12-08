import 'json.dart';

/// Пользователь (ответ /api/mobile/auth/me): логин, роль user/admin.
class AppUser {
  final int id;
  final String? username;
  final String email;
  final String name;
  final String role;

  const AppUser({
    required this.id,
    required this.email,
    required this.name,
    this.username,
    this.role = 'user',
  });

  bool get isAdmin => role == 'admin';
  String get roleName => isAdmin ? 'Администратор' : 'Пользователь';

  factory AppUser.fromJson(Json json) => AppUser(
    id: json['id'] as int,
    username: json['username'] as String?,
    email: json['email'] as String,
    name: json['name'] as String,
    role: (json['role'] as String?) ?? 'user',
  );

  Json toJson() => {
    'id': id,
    'username': username,
    'email': email,
    'name': name,
    'role': role,
  };
}
