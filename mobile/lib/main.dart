import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';
import 'data/academy_repository.dart';
import 'domain/study_controller.dart';
import 'presentation/app.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final prefs = await SharedPreferences.getInstance();
  const configured = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8017',
  );
  final controller = StudyController(
    AcademyRepository(http.Client(), prefs, configured),
  );
  runApp(AcademyApp(controller: controller));
  await controller.initialize();
}
