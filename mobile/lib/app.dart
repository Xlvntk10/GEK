import 'dart:async';
import 'package:material_ui/material_ui.dart';
import 'providers/auth_controller.dart';
import 'providers/study_controller.dart';
import 'providers/words_controller.dart';
import 'screens/home_shell.dart';
import 'screens/login_screen.dart';
import 'theme/app_theme.dart';

/// Корневой виджет: выбирает экран входа или главную по состоянию авторизации.
class AcademyApp extends StatefulWidget {
  final AuthController auth;
  final StudyController study;
  final WordsController words;
  const AcademyApp({
    super.key,
    required this.auth,
    required this.study,
    required this.words,
  });
  @override
  State<AcademyApp> createState() => _AcademyAppState();
}

class _AcademyAppState extends State<AcademyApp> with WidgetsBindingObserver {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && widget.auth.signedIn) {
      unawaited(widget.study.refresh());
      unawaited(widget.words.load());
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Academy AI',
    debugShowCheckedModeBanner: false,
    theme: buildAcademyTheme(),
    home: AnimatedBuilder(
      animation: widget.auth,
      builder: (_, _) => switch (widget.auth.status) {
        AuthStatus.unknown => const Scaffold(
          body: Center(child: CircularProgressIndicator()),
        ),
        AuthStatus.signedOut => LoginScreen(auth: widget.auth),
        AuthStatus.signedIn => HomeShell(
          key: ValueKey(widget.auth.user!.id),
          auth: widget.auth,
          study: widget.study,
          words: widget.words,
        ),
      },
    ),
  );
}
