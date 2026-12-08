import 'package:material_ui/material_ui.dart';
import '../models/models.dart';
import '../theme/app_theme.dart';

/// Карточка слова в списке словаря.
class WordCard extends StatelessWidget {
  final Word word;
  final VoidCallback? onTap;
  final VoidCallback? onToggle;
  final VoidCallback? onDelete;
  const WordCard({
    super.key,
    required this.word,
    this.onTap,
    this.onToggle,
    this.onDelete,
  });

  @override
  Widget build(BuildContext context) => Card(
    key: Key('word-${word.id}'),
    margin: const EdgeInsets.only(bottom: 10),
    child: ListTile(
      contentPadding: const EdgeInsets.fromLTRB(16, 8, 8, 8),
      onTap: onTap,
      leading: IconButton(
        tooltip: word.isLearned ? 'Вернуть в изучение' : 'Отметить выученным',
        onPressed: onToggle,
        icon: Icon(
          word.isLearned ? Icons.check_circle : Icons.radio_button_unchecked,
          color: academyAccent,
        ),
      ),
      title: Text(
        word.term,
        style: TextStyle(
          fontWeight: FontWeight.w600,
          decoration: word.isLearned ? TextDecoration.lineThrough : null,
        ),
      ),
      subtitle: Text(
        '${word.translation}\n${skills[word.skill] ?? word.skill} · ${word.level} · ${'★' * word.difficulty}',
      ),
      isThreeLine: true,
      trailing: IconButton(
        key: Key('delete-word-${word.id}'),
        tooltip: 'Удалить слово',
        onPressed: onDelete,
        icon: const Icon(Icons.delete_outline),
      ),
    ),
  );
}
