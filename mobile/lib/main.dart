import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'app.dart';
import 'providers/auth_controller.dart';
import 'providers/study_controller.dart';
import 'providers/words_controller.dart';
import 'repositories/academy_repository.dart';
import 'repositories/auth_repository.dart';
import 'repositories/words_repository.dart';
import 'services/api_client.dart';
import 'services/cache_service.dart';
import 'services/token_storage.dart';

/// Сборка зависимостей: services → repositories → providers → UI.
Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  const baseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8017',
  );
  final api = ApiClient(http.Client(), baseUrl, tokens: const SecureTokenStorage());
  final cache = CacheService(prefs);
  final auth = AuthController(AuthRepository(api, cache));
  final words = WordsController(
    WordsRepository(api, cache),
    onUnauthorized: auth.sessionExpired,
  );
  final study = StudyController(AcademyRepository(api, cache));
  runApp(AcademyApp(auth: auth, study: study, words: words));
  await auth.restore();
}
