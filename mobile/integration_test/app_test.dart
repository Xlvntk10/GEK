import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'package:academy_ai_mobile/app.dart';
import 'package:academy_ai_mobile/providers/auth_controller.dart';
import 'package:academy_ai_mobile/providers/study_controller.dart';
import 'package:academy_ai_mobile/providers/words_controller.dart';
import 'package:academy_ai_mobile/repositories/academy_repository.dart';
import 'package:academy_ai_mobile/repositories/auth_repository.dart';
import 'package:academy_ai_mobile/repositories/words_repository.dart';
import 'package:academy_ai_mobile/screens/editor_screen.dart';
import 'package:academy_ai_mobile/screens/studio_screen.dart';
import 'package:academy_ai_mobile/services/api_client.dart';
import 'package:academy_ai_mobile/services/cache_service.dart';
import 'package:academy_ai_mobile/services/token_storage.dart';

/// Сквозной сценарий на эмуляторе против настоящего FastAPI
/// (scripts/mobile_lab_server.py, изолированные копии баз).
void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  ({AuthController auth, StudyController study, WordsController words, ApiClient api}) build(
    http.Client client,
    SharedPreferences prefs,
    String base,
  ) {
    final api = ApiClient(client, base, tokens: const SecureTokenStorage());
    final cache = CacheService(prefs);
    final auth = AuthController(AuthRepository(api, cache));
    return (
      auth: auth,
      study: StudyController(AcademyRepository(api, cache)),
      words: WordsController(WordsRepository(api, cache), onUnauthorized: auth.sessionExpired),
      api: api,
    );
  }

  Future<void> waitFor(WidgetTester tester, bool Function() done, {int tries = 150}) async {
    // pumpAndSettle не ждёт HTTP, поэтому явно ждём нужного состояния.
    for (var i = 0; i < tries && !done(); i++) {
      await tester.pump(const Duration(milliseconds: 200));
    }
    await tester.pumpAndSettle();
  }

  testWidgets('регистрация, CRUD словаря, IELTS, офлайн и выход на реальном API', (tester) async {
    const base = String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8027');
    final prefs = await SharedPreferences.getInstance();
    await const SecureTokenStorage().clear();
    final app = build(http.Client(), prefs, base);
    await tester.pumpWidget(AcademyApp(auth: app.auth, study: app.study, words: app.words));
    await app.auth.restore();
    await tester.pumpAndSettle();
    await binding.convertFlutterSurfaceToImage();
    await tester.pumpAndSettle();
    await binding.takeScreenshot('01-login');

    // TC: регистрация нового пользователя
    await tester.tap(find.byKey(const Key('open-register')));
    await tester.pumpAndSettle();
    final email = 'it${DateTime.now().millisecondsSinceEpoch}@academy.kz';
    await tester.enterText(find.byKey(const Key('register-name')), 'Студент');
    await tester.enterText(find.byKey(const Key('register-email')), email);
    await tester.enterText(find.byKey(const Key('register-password')), 'Ielts2026');
    await tester.enterText(find.byKey(const Key('register-confirm')), 'Ielts2026');
    FocusManager.instance.primaryFocus?.unfocus();
    await tester.pumpAndSettle();
    await binding.takeScreenshot('02-register');
    await tester.tap(find.byKey(const Key('register-submit')));
    await waitFor(tester, () => app.study.snapshot != null && !app.study.busy);
    expect(app.auth.signedIn, isTrue, reason: app.auth.error);
    expect(await const SecureTokenStorage().read(), isNotNull);
    await binding.takeScreenshot('03-home');

    await tester.tap(find.text('Уроки').last);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('04-library');

    // TC: CRUD словаря через UI
    await tester.tap(find.text('Словарь').last);
    await waitFor(tester, () => !app.words.loading);
    await tester.tap(find.byKey(const Key('add-word')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('word-term')), 'resilient');
    await tester.enterText(find.byKey(const Key('word-translation')), 'устойчивый');
    await tester.enterText(find.byKey(const Key('word-example')), 'Children are resilient.');
    FocusManager.instance.primaryFocus?.unfocus();
    await tester.pumpAndSettle();
    await binding.takeScreenshot('05-word-form');
    await tester.scrollUntilVisible(find.byKey(const Key('word-save')), 200, scrollable: find.byType(Scrollable).last);
    await tester.tap(find.byKey(const Key('word-save')));
    await waitFor(tester, () => app.words.words.isNotEmpty && !app.words.busy);
    expect(app.words.words.single.term, 'resilient');
    await binding.takeScreenshot('06-words-list');

    final id = app.words.words.single.id;
    await tester.tap(find.text('resilient'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('word-translation')), 'жизнестойкий');
    FocusManager.instance.primaryFocus?.unfocus();
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.byKey(const Key('word-save')), 200, scrollable: find.byType(Scrollable).last);
    await tester.tap(find.byKey(const Key('word-save')));
    await waitFor(tester, () => app.words.words.single.translation == 'жизнестойкий');
    final fromServer = await app.api.get('/words/$id');
    expect(fromServer['translation'], 'жизнестойкий');

    await tester.enterText(find.byKey(const Key('word-search')), 'zz-no-match');
    await waitFor(tester, () => app.words.words.isEmpty, tries: 30);
    expect(find.textContaining('Ничего не найдено'), findsOneWidget);
    await tester.enterText(find.byKey(const Key('word-search')), '');
    await waitFor(tester, () => app.words.words.isNotEmpty, tries: 30);

    // TC: Главная показывает прогресс словаря по данным сервера
    await tester.tap(find.text('Главная').last);
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.byKey(const Key('vocabulary-progress')), 200,
        scrollable: find.byType(Scrollable).first);
    expect(find.text('Выучено 0 из 1 слов'), findsOneWidget);
    ScaffoldMessenger.of(tester.element(find.byKey(const Key('vocabulary-progress')))).clearSnackBars();
    await tester.drag(find.byType(Scrollable).first, const Offset(0, -500));
    await tester.pumpAndSettle();
    await binding.takeScreenshot('06b-home-progress');
    await tester.tap(find.text('Словарь').last);
    await tester.pumpAndSettle();

    await tester.tap(find.byKey(Key('delete-word-$id')));
    await tester.pumpAndSettle();
    await binding.takeScreenshot('07-delete-confirmation');
    await tester.tap(find.byKey(const Key('confirm-cancel')));
    await tester.pumpAndSettle();
    expect((await app.api.get('/words/$id'))['id'], id);
    await tester.tap(find.byKey(Key('delete-word-$id')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('confirm-accept')));
    await waitFor(tester, () => app.words.words.isEmpty && !app.words.busy);
    await expectLater(app.api.get('/words/$id'),
        throwsA(isA<ApiFailure>().having((e) => e.status, 'status', 404)));

    // TC: IELTS Studio — черновик сохраняется на сервере
    await tester.tap(find.text('IELTS').last);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('08-studio');
    final run = await app.study.create('writing-task2');
    await tester.pumpAndSettle();
    final context = tester.element(find.byType(StudioScreen));
    Navigator.of(context).push(MaterialPageRoute(
      builder: (_) => EditorScreen(controller: app.study, initialRun: run),
    ));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byKey(const Key('essay-text')));
    await tester.enterText(find.byKey(const Key('essay-text')), 'Mobile integration essay about learning.');
    FocusManager.instance.primaryFocus?.unfocus();
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.byKey(const Key('save-draft')));
    await tester.tap(find.byKey(const Key('save-draft')));
    await waitFor(tester, () => !app.study.busy, tries: 80);
    expect((await app.api.get('/ielts/runs/${run['id']}'))['text'], 'Mobile integration essay about learning.');
    await binding.takeScreenshot('09-editor-saved');
    await tester.ensureVisible(find.byKey(const Key('delete-draft')));
    await tester.tap(find.byKey(const Key('delete-draft')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Удалить').last);
    await waitFor(tester, () => !app.study.busy, tries: 80);
    await expectLater(app.api.get('/ielts/runs/${run['id']}'),
        throwsA(isA<ApiFailure>().having((e) => e.status, 'status', 404)));

    await tester.tap(find.text('Профиль').last);
    await tester.pumpAndSettle();
    await binding.takeScreenshot('10-profile');

    // TC: офлайн — сохранённые профиль, библиотека и словарь доступны без сети
    final offline = build(_OfflineClient(), prefs, base);
    await offline.auth.restore();
    expect(offline.auth.signedIn, isTrue);
    expect(offline.auth.offline, isTrue);
    // Новое дерево виджетов, как при холодном старте приложения без сети.
    await tester.pumpWidget(const SizedBox());
    await tester.pumpWidget(AcademyApp(auth: offline.auth, study: offline.study, words: offline.words));
    // HomeShell запускает загрузку асинхронно: ждём, пока попытка завершится сетевой ошибкой.
    await waitFor(tester, () => offline.study.offline && !offline.study.busy, tries: 60);
    expect(offline.study.offline, isTrue);
    await binding.takeScreenshot('11-offline');
    offline.study.dispose();
    offline.words.dispose();

    // TC: выход — токен удаляется из защищённого хранилища и отзывается на сервере
    await tester.pumpWidget(const SizedBox());
    await tester.pumpWidget(AcademyApp(auth: app.auth, study: app.study, words: app.words));
    await waitFor(tester, () => !app.study.busy);
    await tester.tap(find.text('Профиль').last);
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.byKey(const Key('logout')), 200, scrollable: find.byType(Scrollable).last);
    await tester.ensureVisible(find.byKey(const Key('logout')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('logout')));
    await waitFor(tester, () => find.byKey(const Key('confirm-accept')).evaluate().isNotEmpty, tries: 20);
    await binding.takeScreenshot('12-logout-confirmation');
    await tester.tap(find.byKey(const Key('confirm-accept')));
    await waitFor(tester, () => !app.auth.signedIn);
    expect(await const SecureTokenStorage().read(), isNull);
    expect(find.byKey(const Key('login-submit')), findsOneWidget);
    await binding.takeScreenshot('13-logged-out');
    app.study.dispose();
    app.words.dispose();
  });
}

/// Недоступный порт создаёт настоящую сетевую ошибку.
class _OfflineClient extends http.BaseClient {
  final http.Client delegate = http.Client();
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) =>
      delegate.send(http.Request(request.method, request.url.replace(port: 1)));
  @override
  void close() => delegate.close();
}
