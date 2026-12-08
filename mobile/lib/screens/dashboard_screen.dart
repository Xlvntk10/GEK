import 'package:material_ui/material_ui.dart';
import '../providers/study_controller.dart';
import '../providers/words_controller.dart';
import '../theme/app_theme.dart';
import '../utils/filters.dart';
import '../widgets/common.dart';
import '../models/models.dart' show skills;

/// Главная: приветствие, опыт, серия, переходы к урокам, словарю и IELTS.
class DashboardScreen extends StatelessWidget {
  final StudyController controller;
  final WordsController? words;
  final String name;
  final void Function(int) navigate;
  const DashboardScreen({
    super.key,
    required this.controller,
    this.words,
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
                  color: academyAccent,
                  fontSize: 12,
                  letterSpacing: 1.2,
                ),
              ),
              const SizedBox(height: 14),
              const Text(
                'Сегодня — ещё\nодин шаг вперёд',
                style: TextStyle(fontSize: 29, fontWeight: FontWeight.w900, letterSpacing: -0.8),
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
        // Три показателя в один ряд на любой ширине смартфона (320–600 px).
        Row(
          children: [
            Expanded(child: metric('Опыт', '${d['total_xp'] ?? 0} XP', Icons.bolt)),
            const SizedBox(width: 10),
            Expanded(
              child: metric(
                'Серия',
                '${d['current_streak'] ?? 0} дн.',
                Icons.local_fire_department_outlined,
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: metric('Уроки', '${d['completed_lessons'] ?? 0}', Icons.task_alt),
            ),
          ],
        ),
        const SizedBox(height: 22),
        heading('Личный словарь', 'Собирай слова для IELTS и отмечай выученные'),
        if (words != null)
          AnimatedBuilder(
            animation: words!,
            builder: (context, _) => vocabularyProgress(words!.stats),
          ),
        panel(
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.translate, color: academyAccent, size: 32),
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
              const Icon(Icons.edit_note, size: 38, color: academyAccent),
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

  /// Карточка прогресса словаря: реальные данные с сервера (или из офлайн-копии).
  Widget vocabularyProgress(WordStats s) => panel(
    Column(
      key: const Key('vocabulary-progress'),
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          children: [
            Expanded(
              child: Text(
                s.total == 0
                    ? 'Словарь пока пуст'
                    : 'Выучено ${s.learned} из ${s.total} слов',
                style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600),
              ),
            ),
            Text(
              '${s.percent}%',
              style: const TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w700,
                color: academyAccent,
              ),
            ),
          ],
        ),
        const SizedBox(height: 10),
        ClipRRect(
          borderRadius: BorderRadius.circular(6),
          child: LinearProgressIndicator(
            value: s.progress,
            minHeight: 8,
            color: academyAccent,
            backgroundColor: academyHero,
          ),
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 8,
          runSpacing: 6,
          children: [
            for (final entry in s.bySkill.entries)
              Chip(
                visualDensity: VisualDensity.compact,
                label: Text('${skills[entry.key]}: ${entry.value}'),
              ),
          ],
        ),
      ],
    ),
  );

  Widget metric(String label, String value, IconData icon) => panel(
    Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Icon(icon, color: academyAccent),
        const SizedBox(height: 8),
        FittedBox(
          fit: BoxFit.scaleDown,
          alignment: Alignment.centerLeft,
          child: Text(
            value,
            style: const TextStyle(fontSize: 23, fontWeight: FontWeight.w700),
          ),
        ),
        Text(label, overflow: TextOverflow.ellipsis),
      ],
    ),
  );
}
