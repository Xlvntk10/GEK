import 'package:material_ui/material_ui.dart';
import '../providers/study_controller.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';

/// Главная: приветствие, опыт, серия, переходы к урокам, словарю и IELTS.
class DashboardScreen extends StatelessWidget {
  final StudyController controller;
  final String name;
  final void Function(int) navigate;
  const DashboardScreen({
    super.key,
    required this.controller,
    required this.name,
    required this.navigate,
  });

  @override
  Widget build(BuildContext context) {
    final d = controller.snapshot!.dashboard;
    return RefreshIndicator(
      onRefresh: controller.refresh,
      child: pageList([
        heading('Привет, $name!', 'Твой учебный маршрут продолжается'),
        panel(
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'УЧИСЬ В СВОЁМ РИТМЕ',
                style: TextStyle(
                  color: academyGreen,
                  fontSize: 12,
                  letterSpacing: 1.2,
                ),
              ),
              const SizedBox(height: 14),
              const Text(
                'Сегодня — ещё\nодин шаг вперёд',
                style: TextStyle(fontSize: 29, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 14),
              const Text(
                'Открой урок, повтори слова или продолжи свою работу IELTS.',
              ),
              const SizedBox(height: 20),
              FilledButton.icon(
                onPressed: () => navigate(1),
                icon: const Icon(Icons.arrow_forward),
                label: const Text('Продолжить обучение'),
              ),
            ],
          ),
          color: academyHero,
        ),
        Wrap(
          spacing: 12,
          runSpacing: 8,
          children: [
            metric('Опыт', '${d['total_xp'] ?? 0} XP', Icons.bolt),
            metric(
              'Серия',
              '${d['current_streak'] ?? 0} дн.',
              Icons.local_fire_department_outlined,
            ),
            metric('Уроки', '${d['completed_lessons'] ?? 0}', Icons.task_alt),
          ],
        ),
        const SizedBox(height: 22),
        heading('Личный словарь', 'Собирай слова для IELTS и отмечай выученные'),
        panel(
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.translate, color: academyGreen, size: 32),
            title: const Text('Открыть словарь'),
            subtitle: const Text('Поиск, фильтры, добавление и удаление слов'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => navigate(2),
          ),
        ),
        heading('Практика IELTS', 'Тренируй навык и сохраняй свои работы'),
        panel(
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Icon(Icons.edit_note, size: 38, color: academyGreen),
              const SizedBox(height: 12),
              const Text(
                'От идеи к уверенному ответу',
                style: TextStyle(fontSize: 20, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 8),
              const Text(
                'Writing, Reading, Listening в текстовом режиме и Speaking с письменным ответом.',
              ),
              const SizedBox(height: 12),
              TextButton(
                onPressed: () => navigate(3),
                child: const Text('Открыть IELTS Studio →'),
              ),
            ],
          ),
        ),
        Text(
          'Копия обновлена: ${controller.snapshot!.savedAt.toLocal().toString().substring(0, 16)}',
          style: const TextStyle(fontSize: 12, color: academyMuted),
        ),
      ]),
    );
  }

  Widget metric(String label, String value, IconData icon) => SizedBox(
    width: 140,
    child: panel(
      Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: academyGreen),
          const SizedBox(height: 8),
          Text(
            value,
            style: const TextStyle(fontSize: 23, fontWeight: FontWeight.w700),
          ),
          Text(label),
        ],
      ),
    ),
  );
}
