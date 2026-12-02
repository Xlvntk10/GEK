import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:academy_ai_mobile/models/models.dart';
import 'package:academy_ai_mobile/screens/words_screen.dart';
import '../helpers/fake_backend.dart';
import '../helpers/test_app.dart';

Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 8; i++) {
    await tester.pump(const Duration(milliseconds: 120));
  }
}

Future<(TestApp, FakeBackend)> openWords(WidgetTester tester, {List<Word> seed = const []}) async {
  final backend = FakeBackend();
  final app = await TestApp.create(backend: backend);
  await app.auth.register('A', 'a@academy.kz', 'Ielts2026');
  for (final word in seed) {
    await app.words.repository.create(word);
  }
  await tester.pumpWidget(MaterialApp(home: WordsScreen(controller: app.words)));
  await app.words.start(app.auth.user!.id);
  await settle(tester);
  return (app, backend);
}

void main() {
  testWidgets('пустой словарь: подсказка и кнопка добавления', (tester) async {
    final (app, _) = await openWords(tester);
    expect(find.textContaining('Словарь пуст'), findsOneWidget);
    expect(find.byKey(const Key('add-word')), findsOneWidget);
    app.dispose();
  });

  testWidgets('создание слова: валидация формы, POST и уведомление', (tester) async {
    final (app, backend) = await openWords(tester);
    await tester.tap(find.byKey(const Key('add-word')));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.byKey(const Key('word-save')), 200, scrollable: find.byType(Scrollable).last);
    await tester.tap(find.byKey(const Key('word-save')));
    await tester.pump();
    await tester.scrollUntilVisible(find.byKey(const Key('word-term')), -200, scrollable: find.byType(Scrollable).last);
    expect(find.text('Введите слово'), findsOneWidget);
    expect(find.text('Введите перевод'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('word-term')), 'resilient');
    await tester.enterText(find.byKey(const Key('word-translation')), 'устойчивый');
    await tester.scrollUntilVisible(find.byKey(const Key('word-save')), 200, scrollable: find.byType(Scrollable).last);
    await tester.tap(find.byKey(const Key('word-save')));
    await settle(tester);
    expect(find.text('Слово «resilient» добавлено'), findsOneWidget);
    expect(find.text('resilient'), findsOneWidget);
    expect(backend.words.single['term'], 'resilient');
    app.dispose();
  });

  testWidgets('удаление: «Отмена» сохраняет слово, «Удалить» удаляет на сервере', (tester) async {
    final (app, backend) = await openWords(tester,
        seed: [const Word(term: 'commute', translation: 'поездка')]);
    final id = backend.words.single['id'];
    await tester.tap(find.byKey(Key('delete-word-$id')));
    await tester.pumpAndSettle();
    expect(find.text('Удалить слово?'), findsOneWidget);
    await tester.tap(find.byKey(const Key('confirm-cancel')));
    await tester.pumpAndSettle();
    expect(backend.words, hasLength(1));
    await tester.tap(find.byKey(Key('delete-word-$id')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('confirm-accept')));
    await settle(tester);
    expect(backend.words, isEmpty);
    expect(find.text('Слово «commute» удалено'), findsOneWidget);
    app.dispose();
  });

  testWidgets('поиск и фильтр по навыку отправляют query-параметры', (tester) async {
    final (app, backend) = await openWords(tester, seed: [
      const Word(term: 'commute', translation: 'поездка', skill: 'listening'),
      const Word(term: 'meticulous', translation: 'тщательный', skill: 'writing'),
    ]);
    expect(find.text('Найдено: 2'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('word-search')), 'metic');
    await tester.pump(const Duration(milliseconds: 400));
    await settle(tester);
    expect(find.text('Найдено: 1'), findsOneWidget);
    expect(backend.requests.last.url.queryParameters['search'], 'metic');
    await tester.enterText(find.byKey(const Key('word-search')), '');
    await tester.pump(const Duration(milliseconds: 400));
    await settle(tester);
    await tester.tap(find.byKey(const Key('skill-listening')));
    await settle(tester);
    expect(find.text('commute'), findsOneWidget);
    expect(find.text('meticulous'), findsNothing);
    expect(backend.requests.last.url.queryParameters['skill'], 'listening');
    app.dispose();
  });

  testWidgets('офлайн: плашка, копия словаря, кнопки изменения отключены', (tester) async {
    final (app, backend) = await openWords(tester,
        seed: [const Word(term: 'commute', translation: 'поездка')]);
    backend.online = false;
    await app.words.load();
    await settle(tester);
    expect(find.byKey(const Key('status-banner')), findsOneWidget);
    expect(find.text('commute'), findsOneWidget);
    final fab = tester.widget<FloatingActionButton>(find.byKey(const Key('add-word')));
    expect(fab.onPressed, isNull);
    app.dispose();
  });
}
