import 'json.dart';

/// Пользователь мобильного приложения (ответ /api/mobile/auth/me).
class AppUser {
  final int id;
  final String email;
  final String name;

  const AppUser({required this.id, required this.email, required this.name});

  factory AppUser.fromJson(Json json) => AppUser(
    id: json['id'] as int,
    email: json['email'] as String,
    name: json['name'] as String,
  );

  Json toJson() => {'id': id, 'email': email, 'name': name};
}
