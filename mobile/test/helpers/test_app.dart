import 'package:shared_preferences/shared_preferences.dart';
import 'package:academy_ai_mobile/app.dart';
import 'package:academy_ai_mobile/providers/auth_controller.dart';
import 'package:academy_ai_mobile/providers/study_controller.dart';
import 'package:academy_ai_mobile/providers/words_controller.dart';
import 'package:academy_ai_mobile/repositories/academy_repository.dart';
import 'package:academy_ai_mobile/repositories/auth_repository.dart';
import 'package:academy_ai_mobile/repositories/words_repository.dart';
import 'package:academy_ai_mobile/services/api_client.dart';
import 'package:academy_ai_mobile/services/cache_service.dart';
import 'package:academy_ai_mobile/services/token_storage.dart';
import 'fake_backend.dart';

/// Полная сборка приложения поверх FakeBackend (как в main.dart, но без сети).
class TestApp {
  final FakeBackend backend;
  final MemoryTokenStorage tokens;
  final ApiClient api;
  final CacheService cache;
  late final AuthController auth;
  late final StudyController study;
  late final WordsController words;

  TestApp._(this.backend, this.tokens, this.api, this.cache) {
    auth = AuthController(AuthRepository(api, cache));
    words = WordsController(WordsRepository(api, cache), onUnauthorized: auth.sessionExpired);
    study = StudyController(AcademyRepository(api, cache));
  }

  static Future<TestApp> create({
    FakeBackend? backend,
    String? token,
    Map<String, Object> prefs = const {},
  }) async {
    SharedPreferences.setMockInitialValues(prefs);
    final b = backend ?? FakeBackend();
    final tokens = MemoryTokenStorage(token);
    final api = ApiClient(b.client, 'http://localhost:8017', tokens: tokens);
    return TestApp._(b, tokens, api, CacheService(await SharedPreferences.getInstance()));
  }

  AcademyApp get widget => AcademyApp(auth: auth, study: study, words: words);

  void dispose() {
    study.dispose();
    words.dispose();
    auth.dispose();
  }
}
