import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:academy_ai_mobile/models/models.dart';
import 'package:academy_ai_mobile/screens/editor_screen.dart';
import '../helpers/test_app.dart';

void main() {
  testWidgets('черновик IELTS: удаление открывает подтверждение, «Отмена» сохраняет работу', (tester) async {
    final app = await TestApp.create();
    final run = <String, dynamic>{
      'id': 'test', 'test_id': 'writing-task2', 'title': 'Essay', 'section': 'writing',
      'text': '', 'answers': <String, dynamic>{}, 'revision': 0, 'submitted_at': null,
    };
    app.study.snapshot = StudySnapshot(
      dashboard: {}, lessons: [], tests: [], runs: [run], lessonDetails: {},
      testDetails: {
        'writing-task2': {'title': 'Essay', 'instructions': 'Practice', 'content': <String, dynamic>{}},
      },
      savedAt: DateTime.now(),
    );
    await tester.pumpWidget(MaterialApp(home: EditorScreen(controller: app.study, initialRun: run)));
    await tester.ensureVisible(find.byKey(const Key('delete-draft')));
    await tester.tap(find.byKey(const Key('delete-draft')));
    await tester.pumpAndSettle();
    expect(find.text('Удалить черновик?'), findsOneWidget);
    await tester.tap(find.text('Отмена'));
    await tester.pumpAndSettle();
    expect(find.text('Удалить черновик?'), findsNothing);
    expect(app.study.snapshot!.runs, hasLength(1));
    app.dispose();
  });
}
