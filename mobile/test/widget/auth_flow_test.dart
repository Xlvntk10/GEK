import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import '../helpers/fake_backend.dart';
import '../helpers/test_app.dart';

Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 10; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  testWidgets('без токена открывается вход; пустая форма показывает ошибки валидации', (tester) async {
    final app = await TestApp.create();
    await tester.pumpWidget(app.widget);
    await app.auth.restore();
    await tester.pump();
    expect(find.byKey(const Key('login-submit')), findsOneWidget);
    await tester.tap(find.byKey(const Key('login-submit')));
    await tester.pump();
    expect(find.text('Введите логин или email'), findsOneWidget);
    expect(find.text('Введите пароль'), findsOneWidget);
    app.dispose();
  });

  testWidgets('регистрация: валидация паролей, затем вход на главный экран', (tester) async {
    final app = await TestApp.create();
    await tester.pumpWidget(app.widget);
    await app.auth.restore();
    await tester.pump();
    await tester.tap(find.byKey(const Key('open-register')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('register-name')), 'Аружан');
    await tester.enterText(find.byKey(const Key('register-email')), 'aru@academy.kz');
    await tester.enterText(find.byKey(const Key('register-password')), 'Ielts2026');
    await tester.enterText(find.byKey(const Key('register-confirm')), 'Ielts2025');
    await tester.tap(find.byKey(const Key('register-submit')));
    await tester.pump();
    expect(find.text('Пароли не совпадают'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('register-confirm')), 'Ielts2026');
    await tester.tap(find.byKey(const Key('register-submit')));
    await settle(tester);
    expect(find.text('Привет, Аружан!'), findsOneWidget);
    expect(app.tokens.token, isNotNull);
    app.dispose();
  });

  testWidgets('неверный пароль показывает сообщение сервера', (tester) async {
    final backend = FakeBackend();
    final app = await TestApp.create(backend: backend);
    await app.auth.register('A', 'a@academy.kz', 'Ielts2026');
    await app.auth.logout();
    await tester.pumpWidget(app.widget);
    await tester.enterText(find.byKey(const Key('login-email')), 'a@academy.kz');
    await tester.enterText(find.byKey(const Key('login-password')), 'Wrong2026');
    await tester.tap(find.byKey(const Key('login-submit')));
    await settle(tester);
    expect(find.text('Неверный логин или пароль'), findsOneWidget);
    app.dispose();
  });

  for (final width in [320.0, 390.0, 600.0]) {
    testWidgets('навигация по 5 разделам без переполнения, ширина $width', (tester) async {
      tester.view.physicalSize = Size(width, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final app = await TestApp.create();
      await app.auth.register('Аружан', 'a@academy.kz', 'Ielts2026');
      await tester.pumpWidget(app.widget);
      await settle(tester);
      expect(find.text('Привет, Аружан!'), findsOneWidget);
      for (final (tab, title) in [
        ('Уроки', 'Моя библиотека'),
        ('Словарь', 'Личный словарь'),
        ('IELTS', 'IELTS Studio'),
        ('Профиль', 'Мой профиль'),
      ]) {
        await tester.tap(find.text(tab).last);
        await settle(tester);
        expect(find.text(title), findsWidgets, reason: tab);
        expect(tester.takeException(), isNull);
      }
      app.dispose();
    });
  }

  testWidgets('выход требует подтверждения и возвращает на экран входа', (tester) async {
    final app = await TestApp.create();
    await app.auth.register('Аружан', 'a@academy.kz', 'Ielts2026');
    await tester.pumpWidget(app.widget);
    await settle(tester);
    await tester.tap(find.text('Профиль').last);
    await settle(tester);
    await tester.scrollUntilVisible(find.byKey(const Key('logout')), 200, scrollable: find.byType(Scrollable).last);
    await tester.tap(find.byKey(const Key('logout')));
    await tester.pumpAndSettle();
    expect(find.text('Выйти из аккаунта?'), findsOneWidget);
    await tester.tap(find.byKey(const Key('confirm-cancel')));
    await tester.pumpAndSettle();
    expect(app.auth.signedIn, isTrue);
    await tester.tap(find.byKey(const Key('logout')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('confirm-accept')));
    await settle(tester);
    expect(find.byKey(const Key('login-submit')), findsOneWidget);
    expect(app.tokens.token, isNull);
    app.dispose();
  });
}
