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
}
