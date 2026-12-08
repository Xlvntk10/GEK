import 'package:academy_ai_mobile/models/models.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:academy_ai_mobile/utils/validators.dart';

void main() {
  group('Validation', () {
    test('email: пустой и неверный формат отклоняются', () {
      expect(Validation.email(''), 'Введите email');
      expect(Validation.email('student@'), 'Неверный формат email');
      expect(Validation.email('a b@c.kz'), isNotNull);
      expect(Validation.email(' student@academy.kz '), isNull);
    });

    test('email: опасные символы и домен без зоны отклоняются (BUG10)', () {
      expect(Validation.email('<script>@x.kz'), 'Неверный формат email');
      expect(Validation.email('a"b@academy.kz'), 'Неверный формат email');
      expect(Validation.email('student@academy'), 'Неверный формат email');
      expect(Validation.email('first.last+ielts@mail.academy.kz'), isNull);
    });

    test('пароль регистрации: длина, буквы и цифры', () {
      expect(Validation.newPassword('short1'), 'Минимум 8 символов');
      expect(Validation.newPassword('onlyletters'), 'Нужны буквы и цифры');
      expect(Validation.newPassword('12345678'), 'Нужны буквы и цифры');
      expect(Validation.newPassword('x' * 129), 'Не более 128 символов');
      expect(Validation.newPassword('Ielts2026'), isNull);
      expect(Validation.newPassword('Пароль2026'), isNull);
    });

    test('подтверждение пароля сравнивается с оригиналом', () {
      final check = Validation.confirmPassword(() => 'Ielts2026');
      expect(check('Ielts2025'), 'Пароли не совпадают');
      expect(check('Ielts2026'), isNull);
    });

    test('имя: пустое и слишком длинное', () {
      expect(Validation.name('  '), isNotNull);
      expect(Validation.name('x' * 41), isNotNull);
      expect(Validation.name('Аружан'), isNull);
    });

    test('слово и перевод обязательны, ограничены по длине', () {
      expect(Validation.term('   '), 'Введите слово');
      expect(Validation.term('a' * 81), isNotNull);
      expect(Validation.term('resilient'), isNull);
      expect(Validation.translation(''), 'Введите перевод');
      expect(Validation.example('a' * 301), isNotNull);
      expect(Validation.example(''), isNull);
    });

    test('адрес API принимает только http(s)-origin без учётных данных', () {
      for (final value in ['ftp://host', 'abc', 'https://u:p@host', 'http://host/api', 'http://host?q=1']) {
        expect(Validation.apiUrl(value), isNotNull, reason: value);
      }
      expect(Validation.apiUrl('http://10.0.2.2:8017'), isNull);
    });

    test('эссе и ответы IELTS', () {
      expect(Validation.essay(' ', submitting: true), isNotNull);
      expect(Validation.essay('a' * 20000), isNull);
      expect(Validation.essay('a' * 20001), isNotNull);
      expect(Validation.answer('C', ['A', 'B']), isNotNull);
      expect(Validation.answer('A', ['A', 'B']), isNull);
    });
  });

  group('Вход по логину и роли', () {
    test('логин или email', () {
      expect(Validation.login(''), 'Введите логин или email');
      expect(Validation.login('alan'), isNull);
      expect(Validation.login('Student.01'), isNull);
      expect(Validation.login('student@academy.kz'), isNull);
      expect(Validation.login('a b'), 'Неверный формат логина');
      expect(Validation.login('<script>@x.kz'), 'Неверный формат email');
      expect(Validation.optionalUsername(''), isNull);
      expect(Validation.optionalUsername('ab'), isNotNull);
    });

    test('роль пользователя читается из ответа сервера', () {
      final admin = AppUser.fromJson({'id': 1, 'username': 'boss', 'email': 'b@academy.test',
        'name': 'Админ', 'role': 'admin'});
      final legacy = AppUser.fromJson({'id': 2, 'email': 's@academy.test', 'name': 'Студент'});
      expect(admin.isAdmin, isTrue);
      expect(admin.roleName, 'Администратор');
      expect(legacy.role, 'user');
      expect(legacy.username, isNull);
    });
  });
}
