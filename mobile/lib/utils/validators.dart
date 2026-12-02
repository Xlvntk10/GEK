/// Валидация форм. Те же ограничения проверяет и сервер (Pydantic),
/// поэтому клиент просто подсказывает раньше, а не заменяет серверную проверку.
class Validation {
  static final _email = RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$');

  static String? name(String? value) {
    if (value == null || value.trim().isEmpty) return 'Введите имя';
    if (value.trim().length > 40) return 'Не более 40 символов';
    return null;
  }

  static String? email(String? value) {
    final v = value?.trim() ?? '';
    if (v.isEmpty) return 'Введите email';
    if (v.length > 254 || !_email.hasMatch(v)) return 'Неверный формат email';
    return null;
  }

  static String? loginPassword(String? value) {
    if (value == null || value.isEmpty) return 'Введите пароль';
    return null;
  }

  static String? newPassword(String? value) {
    final v = value ?? '';
    if (v.length < 8) return 'Минимум 8 символов';
    if (v.length > 128) return 'Не более 128 символов';
    if (!RegExp(r'[A-Za-zА-Яа-яЁё]').hasMatch(v) || !RegExp(r'\d').hasMatch(v)) {
      return 'Нужны буквы и цифры';
    }
    return null;
  }

  static String? Function(String?) confirmPassword(String Function() original) =>
      (value) => value != original() ? 'Пароли не совпадают' : null;

  static String? term(String? value) {
    final v = value?.trim() ?? '';
    if (v.isEmpty) return 'Введите слово';
    if (v.length > 80) return 'Не более 80 символов';
    return null;
  }

  static String? translation(String? value) {
    final v = value?.trim() ?? '';
    if (v.isEmpty) return 'Введите перевод';
    if (v.length > 120) return 'Не более 120 символов';
    return null;
  }

  static String? example(String? value) =>
      (value?.trim().length ?? 0) > 300 ? 'Не более 300 символов' : null;

  static String? apiUrl(String? value) {
    final uri = Uri.tryParse(value?.trim() ?? '');
    if (uri == null ||
        !['http', 'https'].contains(uri.scheme) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        (uri.path.isNotEmpty && uri.path != '/')) {
      return 'Адрес сервера: http://10.0.2.2:8017';
    }
    return null;
  }

  static String? essay(String value, {bool submitting = false}) {
    if (submitting && value.trim().isEmpty) {
      return 'Напишите ответ перед завершением';
    }
    if (value.length > 20000) return 'Не более 20 000 символов';
    return null;
  }

  static String? answer(String value, List<dynamic> options) {
    if (value.length > 500) return 'Не более 500 символов';
    if (options.isNotEmpty && value.isNotEmpty && !options.contains(value)) {
      return 'Выберите предложенный вариант';
    }
    return null;
  }
}
