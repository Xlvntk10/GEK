import 'package:material_ui/material_ui.dart';
import '../providers/study_controller.dart';
import '../theme/app_theme.dart';
import '../utils/filters.dart';
import '../widgets/common.dart';
import 'lesson_screen.dart';

/// Библиотека уроков: поиск, фильтр по предмету, сортировка.
class LessonsScreen extends StatefulWidget {
  final StudyController controller;
  const LessonsScreen({super.key, required this.controller});
  @override
  State<LessonsScreen> createState() => _LessonsScreenState();
}

class _LessonsScreenState extends State<LessonsScreen> {
  String query = '', subject = 'all', sort = 'position';

  @override
  Widget build(BuildContext context) {
    final items = filterLessons(
      widget.controller.snapshot!.lessons,
      query,
      subject,
      sort,
    );
    return pageList([
      heading('Моя библиотека', 'Английский и Python. Теория всегда под рукой.'),
      TextField(
        key: const Key('lesson-search'),
        onChanged: (v) => setState(() => query = v),
        decoration: const InputDecoration(
          labelText: 'Найти урок',
          prefixIcon: Icon(Icons.search),
        ),
      ),
      const SizedBox(height: 12),
      Wrap(
        spacing: 8,
        children: [
          for (final entry in {
            'all': 'Все',
            'english': 'Английский',
            'python': 'Python',
          }.entries)
            ChoiceChip(
              label: Text(entry.value),
              selected: subject == entry.key,
              onSelected: (_) => setState(() => subject = entry.key),
            ),
        ],
      ),
      DropdownButtonFormField<String>(
        initialValue: sort,
        isExpanded: true,
        decoration: const InputDecoration(labelText: 'Сортировка'),
        items: const [
          DropdownMenuItem(value: 'position', child: Text('По учебному порядку')),
          DropdownMenuItem(value: 'title', child: Text('По названию')),
          DropdownMenuItem(value: 'duration', child: Text('По длительности')),
        ],
        onChanged: (v) => setState(() => sort = v!),
      ),
      const SizedBox(height: 20),
      Text('Найдено: ${items.length}'),
      const SizedBox(height: 12),
      if (items.isEmpty)
        panel(const Text('Уроки не найдены. Измените запрос или фильтр.')),
      for (final item in items)
        panel(
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '${item['subject'] == 'python' ? 'PYTHON' : 'ENGLISH'} · ${item['level']}',
                style: const TextStyle(color: academyAccent),
              ),
              const SizedBox(height: 8),
              Text(
                item['title'],
                style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w600),
              ),
              const SizedBox(height: 8),
              Text(item['summary']),
              const SizedBox(height: 12),
              Text(
                '${item['duration_minutes']} мин · ${item['mastered'] == true ? 'Освоено' : 'Теория'}',
              ),
              TextButton(
                onPressed: () => Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => LessonScreen(
                      lesson: widget.controller.snapshot!.lessonDetails[item['slug']]!,
                    ),
                  ),
                ),
                child: const Text('Читать урок →'),
              ),
            ],
          ),
        ),
    ]);
  }
}
