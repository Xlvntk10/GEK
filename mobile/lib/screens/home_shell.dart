import 'dart:async';
import 'package:material_ui/material_ui.dart';
import '../providers/auth_controller.dart';
import '../providers/study_controller.dart';
import '../providers/words_controller.dart';
import '../theme/app_theme.dart';
import '../widgets/confirm_dialog.dart';
import '../widgets/status_banner.dart';
import 'dashboard_screen.dart';
import 'lessons_screen.dart';
import 'profile_screen.dart';
import 'studio_screen.dart';
import 'words_screen.dart';

/// Главная оболочка после входа: нижняя навигация по 5 разделам.
class HomeShell extends StatefulWidget {
  final AuthController auth;
  final StudyController study;
  final WordsController words;
  const HomeShell({
    super.key,
    required this.auth,
    required this.study,
    required this.words,
  });
  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int index = 0;

  @override
  void initState() {
    super.initState();
    unawaited(widget.study.start());
    unawaited(widget.words.start(widget.auth.user!.id));
  }

  Future<void> logout() async {
    if (!await confirmAction(
      context,
      title: 'Выйти из аккаунта?',
      message: 'Токен будет удалён с устройства и отозван на сервере. Слова останутся на сервере.',
      action: 'Выйти',
      destructive: false,
    )) {
      return;
    }
    widget.study.stop();
    await widget.words.repository.clearCache();
    widget.words.clear();
    await widget.auth.logout();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: widget.study,
    builder: (context, _) {
      final c = widget.study;
      final snapshot = c.snapshot;
      final user = widget.auth.user!;
      final needsLibrary = index != 2;
      return Scaffold(
        appBar: AppBar(
          title: const Text('Academy AI', style: TextStyle(fontWeight: FontWeight.w700)),
          actions: [
            IconButton(
              tooltip: 'Обновить данные',
              onPressed: c.busy
                  ? null
                  : () {
                      c.refresh();
                      widget.words.load();
                    },
              icon: const Icon(Icons.sync),
            ),
          ],
        ),
        body: SafeArea(
          child: Column(
            children: [
              if (c.busy && needsLibrary) const LinearProgressIndicator(minHeight: 3),
              if (needsLibrary && (c.offline || c.error != null || c.storageWarning != null))
                StatusBanner(
                  c.offline
                      ? 'Нет связи с сервером. Сохранённые данные доступны для чтения.'
                      : c.error ?? c.storageWarning!,
                ),
              Expanded(
                child: index == 2
                    ? WordsScreen(controller: widget.words)
                    : snapshot == null
                    ? emptyLibrary(c)
                    : switch (index) {
                        0 => DashboardScreen(
                          controller: c,
                          words: widget.words,
                          name: user.name,
                          navigate: (i) => setState(() => index = i),
                        ),
                        1 => LessonsScreen(controller: c),
                        3 => StudioScreen(controller: c),
                        _ => ProfileScreen(controller: c, user: user, onLogout: logout),
                      },
              ),
            ],
          ),
        ),
        bottomNavigationBar: NavigationBar(
          selectedIndex: index,
          onDestinationSelected: (i) => setState(() => index = i),
          destinations: const [
            NavigationDestination(
              icon: Icon(Icons.home_outlined),
              selectedIcon: Icon(Icons.home),
              label: 'Главная',
            ),
            NavigationDestination(icon: Icon(Icons.menu_book_outlined), label: 'Уроки'),
            NavigationDestination(icon: Icon(Icons.translate), label: 'Словарь'),
            NavigationDestination(icon: Icon(Icons.edit_note), label: 'IELTS'),
            NavigationDestination(icon: Icon(Icons.person_outline), label: 'Профиль'),
          ],
        ),
      );
    },
  );

  Widget emptyLibrary(StudyController c) => Center(
    child: Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.cloud_off, size: 48, color: academyAccent),
          const SizedBox(height: 16),
          Text(
            c.busy
                ? 'Загружаем учебную библиотеку…'
                : 'Пока нет сохранённых данных. Запусти сервер Academy AI на компьютере.',
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 16),
          FilledButton(
            onPressed: c.busy ? null : c.refresh,
            child: const Text('Повторить'),
          ),
          TextButton(
            key: const Key('logout-empty'),
            onPressed: logout,
            child: const Text('Выйти из аккаунта'),
          ),
        ],
      ),
    ),
  );
}
