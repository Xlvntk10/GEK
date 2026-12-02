import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import '../utils/validators.dart';
import 'token_storage.dart';

/// Ошибка API. status == null означает сетевую ошибку (офлайн).
class ApiFailure implements Exception {
  final String message;
  final int? status;
  const ApiFailure(this.message, [this.status]);
  bool get network => status == null;
  bool get unauthorized => status == 401;
  @override
  String toString() => message;
}

/// HTTP-клиент FastAPI: базовый адрес, Bearer-токен, тайм-аут, понятные ошибки.
class ApiClient {
  final http.Client client;
  final TokenStorage tokens;
  final String baseUrl;
  final Duration timeout;

  ApiClient(
    this.client,
    String base, {
    TokenStorage? tokens,
    this.timeout = const Duration(seconds: 12),
  }) : tokens = tokens ?? MemoryTokenStorage(),
       baseUrl = base.replaceFirst(RegExp(r'/$'), '');

  Future<dynamic> get(String path, [Map<String, String>? query]) =>
      send('GET', path, query: query);
  Future<dynamic> post(String path, [Object? body]) =>
      send('POST', path, body: body ?? const {});
  Future<dynamic> patch(String path, Object body) =>
      send('PATCH', path, body: body);
  Future<dynamic> delete(String path) => send('DELETE', path);

  Future<dynamic> send(
    String method,
    String path, {
    Object? body,
    Map<String, String>? query,
  }) async {
    final configurationError = Validation.apiUrl(baseUrl);
    if (configurationError != null) throw ApiFailure(configurationError, 422);
    final uri = Uri.parse('$baseUrl/api$path').replace(queryParameters: query);
    final token = await tokens.read();
    final request = http.Request(method, uri)
      ..headers.addAll({
        'Accept': 'application/json',
        if (body != null) 'Content-Type': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      });
    if (body != null) request.body = jsonEncode(body);
    try {
      final response = await http.Response.fromStream(
        await client.send(request).timeout(timeout),
      ).timeout(timeout);
      return _decode(response);
    } on TimeoutException {
      throw const ApiFailure('Сервер не отвечает. Доступна сохранённая копия.');
    } on http.ClientException {
      throw const ApiFailure(
        'Нет связи с сервером. Доступна сохранённая копия.',
      );
    }
  }

  dynamic _decode(http.Response response) {
    dynamic value;
    if (response.bodyBytes.isNotEmpty) {
      try {
        value = jsonDecode(utf8.decode(response.bodyBytes));
      } catch (_) {
        throw ApiFailure('Сервер вернул непонятный ответ', response.statusCode);
      }
    }
    if (response.statusCode >= 200 && response.statusCode < 300) return value;
    final detail = value is Map ? value['detail'] : null;
    throw ApiFailure(
      detail is String
          ? detail
          : detail is List && detail.isNotEmpty
          ? 'Проверьте данные: ${detail.first['msg']}'
          : switch (response.statusCode) {
              401 => 'Сессия завершилась. Войдите снова.',
              404 => 'Запись не найдена.',
              409 => 'Данные изменились. Обновите экран.',
              422 => 'Проверьте введённые данные.',
              _ => 'Ошибка сервера (${response.statusCode}). Повторите позже.',
            },
      response.statusCode,
    );
  }

  void close() => client.close();
}
