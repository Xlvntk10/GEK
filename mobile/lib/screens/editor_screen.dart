import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import '../models/models.dart';
import '../providers/study_controller.dart';
import '../theme/app_theme.dart';
import '../utils/validators.dart';
import '../widgets/common.dart';

/// Редактор работы IELTS: сохранение черновика, завершение, удаление с подтверждением.
class EditorScreen extends StatefulWidget {
  final StudyController controller;
  final Json initialRun;
  const EditorScreen({
    super.key,
    required this.controller,
    required this.initialRun,
  });
  @override
  State<EditorScreen> createState() => _EditorScreenState();
}

class _EditorScreenState extends State<EditorScreen> {
  late Json run = Map.of(widget.initialRun);
  late Json answers = Map<String, dynamic>.from(run['answers']);
  late final text = TextEditingController(text: run['text']);
  final form = GlobalKey<FormState>();
  bool saving = false, dirty = false, allowPop = false;
  String? error;
  Json get test => widget.controller.snapshot!.testDetails[run['test_id']]!;
  bool get readOnly => run['submitted_at'] != null || widget.controller.offline || widget.controller.busy;
  @override
  void dispose() {
    text.dispose();
    super.dispose();
  }

  Future<void> save(bool submit) async {
    if (!form.currentState!.validate()) return;
    if (submit && ['writing', 'speaking'].contains(run['section'])) {
      final problem = Validation.essay(text.text, submitting: true);
      if (problem != null) {
        setState(() => error = problem);
        return;
      }
    }
    setState(() {
      saving = true;
      error = null;
    });
    try {
      final saved = await widget.controller.save(
        run,
        text.text,
        answers,
        submit: submit,
      );
      if (!mounted) return;
      setState(() {
        run = saved;
        dirty = false;
      });
      notice(
        context,
        submit
            ? 'Работа завершена и сохранена'
            : 'Черновик сохранён на сервере',
      );
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  Future<bool> confirm(String title, String message, String action) async =>
      await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(title),
          content: Text(message),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: const Text('Отмена'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: Text(action),
            ),
          ],
        ),
      ) ??
      false;

  Future<void> remove() async {
    if (!await confirm(
      'Удалить черновик?',
      'Работа исчезнет из приложения и с сайта. Завершённые результаты останутся.',
      'Удалить',
    )) {
      return;
    }
    setState(() {
      saving = true;
      error = null;
    });
    try {
      await widget.controller.delete(run);
      if (!mounted) return;
      setState(() {
        dirty = false;
        allowPop = true;
      });
      notice(context, 'Черновик удалён');
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) Navigator.pop(context);
      });
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) => buildEditor(context),
    );
  }

  Widget buildEditor(BuildContext context) {
    if (widget.controller.snapshot == null) {
      return Scaffold(
        appBar: AppBar(title: const Text('Работа недоступна')),
        body: const SafeArea(child: Padding(
          padding: EdgeInsets.all(24),
          child: Text('Подключение к профилю изменилось. Вернитесь к выбору профиля.'),
        )),
      );
    }
    final content = test['content'] as Map;
    final result = run['result'] as Map?;
    return PopScope(
      canPop: allowPop || (!dirty && !saving),
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop || saving) return;
        if (await confirm(
          'Выйти без сохранения?',
          'Текст изменён. Вернись к работе, чтобы сохранить его на сервере.',
          'Выйти',
        )) {
          if (!mounted) return;
          setState(() => allowPop = true);
          WidgetsBinding.instance.addPostFrameCallback((_) {
            if (mounted) Navigator.pop(context);
          });
        }
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(run['submitted_at'] == null ? 'Моя работа' : 'Результат'),
        ),
        body: SafeArea(
          child: Form(
            key: form,
            child: formPage([
              heading(test['title'], test['instructions']),
              if (saving) const LinearProgressIndicator(),
              if (widget.controller.offline)
                panel(
                  const Text(
                    'Офлайн-просмотр. Для сохранения восстанови связь с сервером.',
                  ),
                ),
              if (error != null)
                panel(
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        error!,
                        style: TextStyle(
                          color: Theme.of(context).colorScheme.error,
                        ),
                      ),
                      TextButton.icon(
                        onPressed: () async {
                          await Clipboard.setData(
                            ClipboardData(text: text.text),
                          );
                          if (context.mounted) {
                            notice(context, 'Текст скопирован');
                          }
                        },
                        icon: const Icon(Icons.copy),
                        label: const Text('Скопировать мой текст'),
                      ),
                      const Text(
                        'При конфликте скопируй текст, вернись к списку, обнови данные и снова открой работу.',
                      ),
                    ],
                  ),
                ),
              if (content['introduction'] != null)
                Padding(
                  padding: const EdgeInsets.only(bottom: 16),
                  child: Text(content['introduction']),
                ),
              if (content['transcript'] != null)
                panel(
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Listening · текстовый режим',
                        style: TextStyle(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 8),
                      SelectableText(content['transcript']),
                    ],
                  ),
                ),
              if (content['passage'] != null)
                panel(SelectableText(content['passage'])),
              if (content['prompt'] != null)
                panel(SelectableText(content['prompt']), color: academyHero),
              if (content['table'] != null)
                panel(
                  SingleChildScrollView(
                    scrollDirection: Axis.horizontal,
                    child: DataTable(
                      columns: [
                        for (final h in content['table']['headers'])
                          DataColumn(label: Text(h)),
                      ],
                      rows: [
                        for (final row in content['table']['rows'])
                          DataRow(
                            cells: [
                              for (final cell in row) DataCell(Text(cell)),
                            ],
                          ),
                      ],
                    ),
                  ),
                ),
              for (final q in content['questions'] ?? [])
                panel(
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        q['prompt'],
                        style: const TextStyle(fontWeight: FontWeight.w600),
                      ),
                      const SizedBox(height: 12),
                      if ((q['options'] as List).isEmpty)
                        TextFormField(
                          initialValue: answers[q['id']] ?? '',
                          readOnly: readOnly || saving,
                          maxLength: 500,
                          decoration: const InputDecoration(labelText: 'Ответ'),
                          validator: (v) =>
                              Validation.answer(v ?? '', q['options']),
                          onChanged: (v) => setState(() {
                            answers[q['id']] = v;
                            dirty = true;
                          }),
                        )
                      else
                        DropdownButtonFormField<String>(
                          initialValue: answers[q['id']],
                          isExpanded: true,
                          decoration: const InputDecoration(
                            labelText: 'Выберите ответ',
                          ),
                          items: [
                            for (final option in q['options'])
                              DropdownMenuItem(
                                value: option as String,
                                child: Text(option),
                              ),
                          ],
                          validator: (v) =>
                              Validation.answer(v ?? '', q['options']),
                          onChanged: readOnly || saving
                              ? null
                              : (v) => setState(() {
                                  answers[q['id']] = v;
                                  dirty = true;
                                }),
                        ),
                    ],
                  ),
                ),
              if (['writing', 'speaking'].contains(run['section'])) ...[
                TextFormField(
                  key: const Key('essay-text'),
                  controller: text,
                  readOnly: readOnly || saving,
                  minLines: 8,
                  maxLines: 18,
                  maxLength: 20000,
                  decoration: const InputDecoration(
                    labelText: 'Твой ответ на английском',
                  ),
                  validator: (v) => Validation.essay(v ?? ''),
                  onChanged: (_) => setState(() {
                    dirty = true;
                    error = null;
                  }),
                ),
                Text(
                  'Слов примерно: ${text.text.trim().isEmpty ? 0 : text.text.trim().split(RegExp(r'\s+')).length}',
                ),
                const SizedBox(height: 16),
              ],
              if (run['submitted_at'] == null) ...[
                FilledButton.icon(
                  key: const Key('save-draft'),
                  onPressed: readOnly || saving ? null : () => save(false),
                  icon: const Icon(Icons.save_outlined),
                  label: const Text('Сохранить черновик'),
                ),
                const SizedBox(height: 10),
                OutlinedButton(
                  onPressed: readOnly || saving ? null : () => save(true),
                  child: const Text('Завершить тренировку'),
                ),
                const SizedBox(height: 10),
                TextButton.icon(
                  key: const Key('delete-draft'),
                  onPressed: readOnly || saving ? null : remove,
                  icon: const Icon(Icons.delete_outline),
                  label: const Text('Удалить черновик'),
                ),
                const Text(
                  'Сохраняй изменения перед выходом. Офлайн доступна последняя загруженная версия.',
                ),
              ],
              if (result != null)
                panel(
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Работа сохранена',
                        style: TextStyle(
                          fontSize: 24,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Text(result['notice'] ?? ''),
                      if (result['score'] != null)
                        Text('Верно: ${result['score']} / ${result['total']}'),
                      if (result['word_count'] != null)
                        Text(
                          'Слов по счётчику сервера: ${result['word_count']}',
                        ),
                      for (final recommendation
                          in result['recommendations'] ?? [])
                        Padding(
                          padding: const EdgeInsets.only(top: 12),
                          child: Text(recommendation),
                        ),
                      for (final answer in result['answers'] ?? [])
                        ListTile(
                          title: Text(answer['prompt']),
                          subtitle: Text(
                            'Ответ: ${answer['correct_answer']}\n${answer['explanation']}',
                          ),
                          leading: Icon(
                            answer['is_correct']
                                ? Icons.check_circle_outline
                                : Icons.error_outline,
                          ),
                        ),
                    ],
                  ),
                ),
              for (final criterion in content['criteria'] ?? [])
                panel(
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        criterion['title'],
                        style: const TextStyle(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 8),
                      Text(criterion['description']),
                    ],
                  ),
                ),
            ]),
          ),
        ),
      ),
    );
  }
}
