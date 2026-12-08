import 'package:material_ui/material_ui.dart';
import '../models/models.dart';
import '../providers/words_controller.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';
import '../widgets/confirm_dialog.dart';
import '../widgets/status_banner.dart';
import '../widgets/word_card.dart';
import 'word_form_screen.dart';

/// Экран «Личный словарь»: полный CRUD через /api/words, поиск, фильтр, сортировка.
class WordsScreen extends StatefulWidget {
  final WordsController controller;
  const WordsScreen({super.key, required this.controller});
  @override
  State<WordsScreen> createState() => _WordsScreenState();
}

class _WordsScreenState extends State<WordsScreen> {
  late final search = TextEditingController(text: widget.controller.query.search);

  @override
  void dispose() {
    search.dispose();
    super.dispose();
  }

  WordsController get c => widget.controller;

  Future<void> openForm([Word? word]) async {
    final message = await Navigator.of(context).push<String>(
      MaterialPageRoute(
        builder: (_) => WordFormScreen(controller: c, word: word),
      ),
    );
    if (message != null && mounted) notice(context, message);
  }

  Future<void> remove(Word word) async {
    if (!await confirmAction(
      context,
      title: 'Удалить слово?',
      message: '«${word.term}» будет удалено из словаря на сервере. Это действие нельзя отменить.',
      action: 'Удалить',
    )) {
      return;
    }
    try {
      await c.delete(word);
      if (mounted) notice(context, 'Слово «${word.term}» удалено');
    } catch (e) {
      if (mounted) notice(context, e.toString(), error: true);
    }
  }

  Future<void> toggle(Word word) async {
    try {
      await c.toggleLearned(word);
      if (mounted) {
        notice(
          context,
          word.isLearned ? 'Слово снова в изучении' : 'Отмечено как выученное',
        );
      }
    } catch (e) {
      if (mounted) notice(context, e.toString(), error: true);
    }
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: c,
    builder: (context, _) => Scaffold(
      backgroundColor: Colors.transparent,
      floatingActionButton: FloatingActionButton.extended(
        key: const Key('add-word'),
        onPressed: c.offline || c.busy ? null : () => openForm(),
        icon: const Icon(Icons.add),
        label: const Text('Слово'),
      ),
      body: Column(
        children: [
          if (c.loading || c.busy) const LinearProgressIndicator(minHeight: 3),
          if (c.offline)
            const StatusBanner(
              'Офлайн: показана сохранённая копия словаря. Изменения недоступны.',
            ),
          if (c.error != null)
            StatusBanner(c.error!, icon: Icons.error_outline),
          Expanded(
            child: RefreshIndicator(
              onRefresh: c.load,
              child: pageList([
                heading('Личный словарь', 'Слова для IELTS — только твои, на сервере'),
                TextField(
                  key: const Key('word-search'),
                  controller: search,
                  onChanged: c.search,
                  decoration: InputDecoration(
                    labelText: 'Поиск: слово, перевод, пример',
                    prefixIcon: const Icon(Icons.search),
                    suffixIcon: search.text.isEmpty
                        ? null
                        : IconButton(
                            tooltip: 'Очистить',
                            onPressed: () {
                              search.clear();
                              c.applyQuery(c.query.copyWith(search: ''));
                            },
                            icon: const Icon(Icons.clear),
                          ),
                  ),
                ),
                const SizedBox(height: 12),
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(
                    children: [
                      for (final entry in {'all': 'Все навыки', ...skills}.entries)
                        Padding(
                          padding: const EdgeInsets.only(right: 8),
                          child: ChoiceChip(
                            key: Key('skill-${entry.key}'),
                            label: Text(entry.value),
                            selected: c.query.skill == entry.key,
                            onSelected: (_) =>
                                c.applyQuery(c.query.copyWith(skill: entry.key)),
                          ),
                        ),
                    ],
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        key: const Key('word-status'),
                        initialValue: c.query.status,
                        isExpanded: true,
                        decoration: const InputDecoration(labelText: 'Статус'),
                        items: const [
                          DropdownMenuItem(value: 'all', child: Text('Все')),
                          DropdownMenuItem(value: 'learning', child: Text('Учу')),
                          DropdownMenuItem(value: 'learned', child: Text('Выучено')),
                        ],
                        onChanged: (v) =>
                            c.applyQuery(c.query.copyWith(status: v)),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: DropdownButtonFormField<String>(
                        key: const Key('word-sort'),
                        initialValue: c.query.sortBy,
                        isExpanded: true,
                        decoration: const InputDecoration(labelText: 'Сортировка'),
                        items: const [
                          DropdownMenuItem(value: 'created_at', child: Text('По дате')),
                          DropdownMenuItem(value: 'term', child: Text('По алфавиту')),
                          DropdownMenuItem(value: 'difficulty', child: Text('По сложности')),
                        ],
                        onChanged: (v) =>
                            c.applyQuery(c.query.copyWith(sortBy: v)),
                      ),
                    ),
                    IconButton(
                      key: const Key('word-order'),
                      tooltip: c.query.ascending ? 'По возрастанию' : 'По убыванию',
                      onPressed: () => c.applyQuery(
                        c.query.copyWith(ascending: !c.query.ascending),
                      ),
                      icon: Icon(
                        c.query.ascending ? Icons.arrow_upward : Icons.arrow_downward,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Text('Найдено: ${c.words.length}', key: const Key('word-count')),
                const SizedBox(height: 8),
                if (c.words.isEmpty && !c.loading)
                  panel(
                    Column(
                      children: [
                        const Icon(Icons.menu_book_outlined, size: 40, color: academyAccent),
                        const SizedBox(height: 8),
                        Text(
                          c.query.isDefault
                              ? 'Словарь пуст. Нажми «+ Слово», чтобы добавить первое.'
                              : 'Ничего не найдено. Измени запрос или фильтр.',
                          textAlign: TextAlign.center,
                        ),
                      ],
                    ),
                  ),
                for (final word in c.words)
                  WordCard(
                    word: word,
                    onTap: c.offline ? null : () => openForm(word),
                    onToggle: c.offline || c.busy ? null : () => toggle(word),
                    onDelete: c.offline || c.busy ? null : () => remove(word),
                  ),
                const SizedBox(height: 72),
              ]),
            ),
          ),
        ],
      ),
    ),
  );
}
