import 'package:material_ui/material_ui.dart';
import '../models/models.dart';
import '../providers/words_controller.dart';
import '../utils/validators.dart';
import '../widgets/common.dart';

/// Экран создания (POST) и редактирования (PATCH) слова с валидацией.
class WordFormScreen extends StatefulWidget {
  final WordsController controller;
  final Word? word;
  const WordFormScreen({super.key, required this.controller, this.word});
  @override
  State<WordFormScreen> createState() => _WordFormScreenState();
}

class _WordFormScreenState extends State<WordFormScreen> {
  final form = GlobalKey<FormState>();
  late final term = TextEditingController(text: widget.word?.term);
  late final translation = TextEditingController(text: widget.word?.translation);
  late final example = TextEditingController(text: widget.word?.example);
  late String skill = widget.word?.skill ?? 'reading';
  late String level = widget.word?.level ?? 'B1';
  late double difficulty = (widget.word?.difficulty ?? 3).toDouble();
  late bool learned = widget.word?.isLearned ?? false;
  bool saving = false;
  String? error;

  bool get editing => widget.word != null;

  @override
  void dispose() {
    term.dispose();
    translation.dispose();
    example.dispose();
    super.dispose();
  }

  Future<void> save() async {
    if (!form.currentState!.validate()) return;
    final value = Word(
      term: term.text,
      translation: translation.text,
      example: example.text,
      skill: skill,
      level: level,
      difficulty: difficulty.round(),
      isLearned: learned,
    );
    setState(() {
      saving = true;
      error = null;
    });
    try {
      final saved = editing
          ? await widget.controller.update(widget.word!, value)
          : await widget.controller.create(value);
      if (!mounted) return;
      Navigator.of(context).pop(
        editing ? 'Изменения сохранены' : 'Слово «${saved.term}» добавлено',
      );
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(editing ? 'Изменить слово' : 'Новое слово')),
    body: SafeArea(
      child: Form(
        key: form,
        child: formPage([
          if (saving) const LinearProgressIndicator(),
          TextFormField(
            key: const Key('word-term'),
            controller: term,
            validator: Validation.term,
            maxLength: 80,
            textInputAction: TextInputAction.next,
            decoration: const InputDecoration(labelText: 'Слово или фраза (English) *'),
          ),
          TextFormField(
            key: const Key('word-translation'),
            controller: translation,
            validator: Validation.translation,
            maxLength: 120,
            textInputAction: TextInputAction.next,
            decoration: const InputDecoration(labelText: 'Перевод *'),
          ),
          TextFormField(
            key: const Key('word-example'),
            controller: example,
            validator: Validation.example,
            maxLength: 300,
            minLines: 2,
            maxLines: 4,
            decoration: const InputDecoration(labelText: 'Пример предложения'),
          ),
          DropdownButtonFormField<String>(
            key: const Key('word-skill'),
            initialValue: skill,
            decoration: const InputDecoration(labelText: 'Навык IELTS'),
            items: [
              for (final e in skills.entries)
                DropdownMenuItem(value: e.key, child: Text(e.value)),
            ],
            onChanged: (v) => setState(() => skill = v!),
          ),
          const SizedBox(height: 12),
          DropdownButtonFormField<String>(
            key: const Key('word-level'),
            initialValue: level,
            decoration: const InputDecoration(labelText: 'Уровень CEFR'),
            items: [
              for (final l in levels) DropdownMenuItem(value: l, child: Text(l)),
            ],
            onChanged: (v) => setState(() => level = v!),
          ),
          const SizedBox(height: 12),
          Text('Сложность: ${'★' * difficulty.round()}'),
          Slider(
            key: const Key('word-difficulty'),
            value: difficulty,
            min: 1,
            max: 5,
            divisions: 4,
            label: '${difficulty.round()}',
            onChanged: (v) => setState(() => difficulty = v),
          ),
          SwitchListTile(
            key: const Key('word-learned'),
            contentPadding: EdgeInsets.zero,
            title: const Text('Уже выучено'),
            value: learned,
            onChanged: (v) => setState(() => learned = v),
          ),
          if (error != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(
                error!,
                key: const Key('word-error'),
                style: TextStyle(color: Theme.of(context).colorScheme.error),
              ),
            ),
          FilledButton.icon(
            key: const Key('word-save'),
            onPressed: saving ? null : save,
            icon: const Icon(Icons.save_outlined),
            label: Text(editing ? 'Сохранить изменения' : 'Добавить слово'),
          ),
        ]),
      ),
    ),
  );
}
