import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:academy_ai_mobile/data/academy_repository.dart';
import 'package:academy_ai_mobile/domain/models.dart';
import 'package:academy_ai_mobile/domain/study_controller.dart';
import 'package:academy_ai_mobile/presentation/app.dart';

Future<StudyController> controller() async {
  SharedPreferences.setMockInitialValues({});
  final prefs = await SharedPreferences.getInstance();
  return StudyController(
    AcademyRepository(http.Client(), prefs, 'http://localhost'),
  );
}

void main() {
  testWidgets('profile choice validates the required name', (tester) async {
    final c = await controller();
    await tester.pumpWidget(AcademyApp(controller: c));
    await tester.tap(find.byKey(const Key('enter-profile')));
    await tester.pump();
    expect(find.text('Введите имя'), findsOneWidget);
    c.dispose();
  });
  for (final width in [320.0, 390.0, 600.0]) {
    testWidgets('navigation and empty states fit width $width', (tester) async {
      tester.view.physicalSize = Size(width, 844);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      final c = await controller();
      c.selected = true;
      c.name = 'Аружан';
      c.snapshot = StudySnapshot(
        dashboard: {
          'total_xp': 0,
          'current_streak': 0,
          'completed_lessons': 0,
          'level': 1,
          'level_title': 'Старт',
          'achievements': [],
        },
        lessons: [],
        tests: [],
        runs: [],
        lessonDetails: {},
        testDetails: {},
        savedAt: DateTime.now(),
      );
      await tester.pumpWidget(AcademyApp(controller: c));
      expect(find.text('Привет, Аружан!'), findsOneWidget);
      await tester.tap(find.text('Уроки').last);
      await tester.pumpAndSettle();
      expect(find.text('Моя библиотека'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.tap(find.text('IELTS').last);
      await tester.pumpAndSettle();
      expect(find.text('IELTS Studio'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.tap(find.text('Профиль').last);
      await tester.pumpAndSettle();
      expect(find.text('Мой профиль'), findsOneWidget);
      expect(tester.takeException(), isNull);
      c.dispose();
    });
  }
  testWidgets('delete opens confirmation and cancel retains editor', (
    tester,
  ) async {
    final c = await controller();
    final run = <String, dynamic>{
      'id': 'test',
      'test_id': 'writing-task2',
      'title': 'Essay',
      'section': 'writing',
      'text': '',
      'answers': <String, dynamic>{},
      'revision': 0,
      'submitted_at': null,
    };
    c.snapshot = StudySnapshot(
      dashboard: {},
      lessons: [],
      tests: [],
      runs: [run],
      lessonDetails: {},
      testDetails: {
        'writing-task2': {
          'title': 'Essay',
          'instructions': 'Practice',
          'content': <String, dynamic>{},
        },
      },
      savedAt: DateTime.now(),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: EditorPage(controller: c, initialRun: run),
      ),
    );
    await tester.ensureVisible(find.byKey(const Key('delete-draft')));
    await tester.tap(find.byKey(const Key('delete-draft')));
    await tester.pumpAndSettle();
    expect(find.text('Удалить черновик?'), findsOneWidget);
    await tester.tap(find.text('Отмена'));
    await tester.pumpAndSettle();
    expect(find.text('Удалить черновик?'), findsNothing);
    expect(c.snapshot!.runs, hasLength(1));
    c.dispose();
  });
}
