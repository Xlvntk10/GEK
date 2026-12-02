import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:academy_ai_mobile/data/academy_repository.dart';
import 'package:academy_ai_mobile/domain/study_controller.dart';
import 'package:academy_ai_mobile/presentation/app.dart';

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('real API, navigation, CRUD, offline cache and screenshots', (
    tester,
  ) async {
    const base = String.fromEnvironment(
      'API_BASE_URL',
      defaultValue: 'http://10.0.2.2:8027',
    );
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove('academy.selected');
    final repository = AcademyRepository(http.Client(), prefs, base);
    final c = StudyController(repository);
    await tester.pumpWidget(AcademyApp(controller: c));
    await c.initialize();
    await tester.pumpAndSettle();
    await binding.convertFlutterSurfaceToImage();
    await tester.pumpAndSettle();
    await binding.takeScreenshot('01-profile-choice');
    await tester.enterText(find.byKey(const Key('profile-name')), 'Студент');
    await tester.tap(find.byKey(const Key('enter-profile')));
    // pumpAndSettle cannot await HTTP; explicitly wait for the loaded state.
    for (var i = 0; i < 150 && (c.busy || c.snapshot == null); i++) {
      await tester.pump(const Duration(milliseconds: 300));
    }
    expect(c.snapshot, isNotNull, reason: c.error);
    expect(c.offline, isFalse);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('02-home');
    await tester.tap(find.text('Уроки').last);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('03-library');
    await tester.enterText(
      find.byKey(const Key('lesson-search')),
      'zz-no-match',
    );
    await tester.pumpAndSettle();
    expect(
      find.text('Уроки не найдены. Измените запрос или фильтр.'),
      findsOneWidget,
    );
    await tester.enterText(find.byKey(const Key('lesson-search')), '');
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Читать урок →').first);
    await tester.tap(find.text('Читать урок →').first);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('04-lesson');
    await tester.pageBack();
    await tester.pumpAndSettle();
    await tester.tap(find.text('IELTS').last);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('05-studio');
    final run = await c.create('writing-task2');
    await tester.pumpAndSettle();
    // Open the same editor route used by the studio's create button.
    final context = tester.element(find.byType(StudioPage));
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => EditorPage(controller: c, initialRun: run),
      ),
    );
    await tester.pumpAndSettle();
    await binding.takeScreenshot('06-editor');
    await tester.ensureVisible(find.byKey(const Key('essay-text')));
    await tester.enterText(
      find.byKey(const Key('essay-text')),
      'Mobile integration essay about learning.',
    );
    tester.testTextInput.hide();
    await tester.ensureVisible(find.byKey(const Key('save-draft')));
    await tester.tap(find.byKey(const Key('save-draft')));
    for (var i = 0; i < 80 && c.busy; i++) {
      await tester.pump(const Duration(milliseconds: 200));
    }
    await tester.pumpAndSettle();
    final web = AcademyRepository(http.Client(), prefs, base);
    final fromWeb = await web.request('/ielts/runs/${run['id']}');
    expect(fromWeb['text'], 'Mobile integration essay about learning.');
    await binding.takeScreenshot('07-saved-draft');
    await tester.ensureVisible(find.byKey(const Key('delete-draft')));
    await tester.tap(find.byKey(const Key('delete-draft')));
    await tester.pumpAndSettle();
    await binding.takeScreenshot('08-delete-confirmation');
    await tester.tap(find.text('Отмена'));
    await tester.pumpAndSettle();
    expect((await web.request('/ielts/runs/${run['id']}'))['id'], run['id']);
    await tester.tap(find.byKey(const Key('delete-draft')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Удалить').last);
    for (var i = 0; i < 80 && c.busy; i++) {
      await tester.pump(const Duration(milliseconds: 200));
    }
    await tester.pumpAndSettle();
    await expectLater(
      web.request('/ielts/runs/${run['id']}'),
      throwsA(isA<ApiFailure>().having((e) => e.status, 'status', 404)),
    );
    await tester.tap(find.text('Профиль').last);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('09-profile');
    expect(repository.readCache(), isNotNull);
    // An unreachable port creates a real transport failure; cache namespace stays unchanged.
    final offline = AcademyRepository(_OfflineClient(), prefs, base);
    final restored = StudyController(offline);
    await restored.initialize();
    expect(restored.offline, isTrue);
    expect(restored.snapshot!.lessons.length, c.snapshot!.lessons.length);
    await tester.pumpWidget(AcademyApp(controller: restored));
    await tester.pumpAndSettle();
    await binding.takeScreenshot('10-offline');
    restored.dispose();
    await c.refresh();
    expect(c.offline, isFalse);
    web.close();
    c.dispose();
  });
}

class _OfflineClient extends http.BaseClient {
  final http.Client delegate = http.Client();
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) =>
      delegate.send(http.Request(request.method, request.url.replace(port: 1)));
  @override
  void close() => delegate.close();
}
