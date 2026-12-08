import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:academy_ai_mobile/models/models.dart';
import '../helpers/test_app.dart';

Future<void> settle(WidgetTester tester) async {
  for (var i = 0; i < 10; i++) {
    await tester.pump(const Duration(milliseconds: 100));
  }
}

void main() {
  testWidgets('главная: прогресс словаря считается по реальным данным API', (tester) async {
    // Высокий экран смартфона: карточка словаря должна попасть в видимую часть ListView.
    await tester.binding.setSurfaceSize(const Size(400, 1600));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    final app = await TestApp.create();
    await app.auth.register('Аружан', 'aru@academy.kz', 'Ielts2026');
    await tester.pumpWidget(app.widget);
    await settle(tester);
    expect(find.byKey(const Key('vocabulary-progress')), findsOneWidget);
    expect(find.text('Словарь пока пуст'), findsOneWidget);
    expect(find.text('0%'), findsOneWidget);

    final first = await app.words.create(
      const Word(term: 'resilient', translation: 'устойчивый', skill: 'writing'),
    );
    await app.words.create(const Word(term: 'coherent', translation: 'связный'));
    await app.words.toggleLearned(first);
    await settle(tester);

    expect(find.text('Выучено 1 из 2 слов'), findsOneWidget);
    expect(find.text('50%'), findsOneWidget);
    expect(find.text('Writing: 1'), findsOneWidget);
    expect(find.text('Reading: 1'), findsOneWidget);
    app.dispose();
  });
}
