/// Валидация форм. Те же ограничения проверяет и сервер (Pydantic),
/// поэтому клиент просто подсказывает раньше, а не заменяет серверную проверку.
class Validation {
  // Та же маска, что и на сервере (app/routers/mobile_auth.py, BUG10):
  // символы <, >, кавычки и пробелы в адресе не допускаются.
  static final _email =
      RegExp(r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$');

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

  // Логин: как на сервере (USERNAME в app/routers/mobile_auth.py).
  static final _username = RegExp(r'^[a-z0-9][a-z0-9._-]{2,31}$');

  /// Вход: логин или email.
  static String? login(String? value) {
    final v = value?.trim().toLowerCase() ?? '';
    if (v.isEmpty) return 'Введите логин или email';
    if (v.contains('@')) return email(v);
    if (!_username.hasMatch(v)) return 'Неверный формат логина';
    return null;
  }

  /// Регистрация: логин необязателен — сервер создаст его из email.
  static String? optionalUsername(String? value) {
    final v = value?.trim().toLowerCase() ?? '';
    if (v.isEmpty) return null;
    if (!_username.hasMatch(v)) return '3–32 символа: латиница, цифры, . _ -';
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
