import 'package:material_ui/material_ui.dart';
import '../models/models.dart';
import '../widgets/common.dart';

/// Теория урока (доступна и офлайн из сохранённой копии).
class LessonScreen extends StatelessWidget {
  final Json lesson;
  const LessonScreen({super.key, required this.lesson});

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Теория урока')),
    body: SafeArea(
      child: pageList([
        heading(lesson['title'], lesson['summary']),
        for (final block in lesson['theory'])
          panel(
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  block['title'],
                  style: const TextStyle(fontSize: 21, fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 12),
                SelectableText(block['body']),
                for (final example in block['examples'])
                  Padding(
                    padding: const EdgeInsets.only(top: 12),
                    child: SelectableText(example),
                  ),
                if (block['code'] != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 12),
                    child: SelectableText(
                      block['code'],
                      style: const TextStyle(fontFamily: 'monospace'),
                    ),
                  ),
              ],
            ),
          ),
        const Text(
          'Упражнения уроков и начисление XP доступны в веб-версии. В мобильной версии практику можно пройти в IELTS Studio.',
        ),
      ]),
    ),
  );
}
