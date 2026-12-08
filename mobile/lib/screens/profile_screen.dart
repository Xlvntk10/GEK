import 'package:material_ui/material_ui.dart';
import '../models/models.dart';
import '../providers/study_controller.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';

/// Профиль: аккаунт, уровень, достижения и выход.
class ProfileScreen extends StatelessWidget {
  final StudyController controller;
  final AppUser user;
  final Future<void> Function() onLogout;
  const ProfileScreen({
    super.key,
    required this.controller,
    required this.user,
    required this.onLogout,
  });

  @override
  Widget build(BuildContext context) {
    final d = controller.snapshot!.dashboard;
    return pageList([
      heading('Мой профиль', 'Аккаунт и учебный прогресс Academy AI'),
      panel(
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const CircleAvatar(
              radius: 28,
              backgroundColor: academyHero,
              child: Icon(Icons.person_outline, size: 30),
            ),
            const SizedBox(height: 16),
            Text(
              user.name,
              style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w600),
            ),
            Text(user.email, style: const TextStyle(color: academyMuted)),
            Text(
              'Логин: ${user.username ?? '—'} · Роль: ${user.roleName}',
              key: const Key('profile-role'),
              style: const TextStyle(color: academyMuted),
            ),
            const SizedBox(height: 8),
            Text('Уровень ${d['level'] ?? 1} · ${d['level_title'] ?? ''}'),
            Text('Всего опыта: ${d['total_xp'] ?? 0} XP'),
            Text('Завершено уроков: ${d['completed_lessons'] ?? 0}'),
          ],
        ),
      ),
      heading('Мои достижения'),
      for (final a in d['achievements'] ?? [])
        Card(
          child: ListTile(
            leading: Icon(
              a['unlocked_on'] == null
                  ? Icons.emoji_events_outlined
                  : Icons.emoji_events,
              color: academyAccent,
            ),
            title: Text(a['title']),
            subtitle: Text('${a['description']}\n${a['progress']} / ${a['target']}'),
          ),
        ),
      const SizedBox(height: 20),
      panel(
        const Text(
          'Учебная библиотека общая с локальным сайтом. Личный словарь привязан к аккаунту. '
          'Приложение проверяет данные каждые 30 секунд и при возвращении на экран.',
        ),
      ),
      OutlinedButton.icon(
        onPressed: controller.busy ? null : controller.refresh,
        icon: const Icon(Icons.sync),
        label: const Text('Обновить с сервера'),
      ),
      const SizedBox(height: 8),
      TextButton.icon(
        key: const Key('logout'),
        onPressed: onLogout,
        icon: const Icon(Icons.logout),
        label: const Text('Выйти из аккаунта'),
      ),
    ]);
  }
}
