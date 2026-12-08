import 'package:material_ui/material_ui.dart';
import '../models/models.dart';
import '../providers/study_controller.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';
import 'editor_screen.dart';

/// IELTS Studio: тесты по секциям, мои работы с поиском, фильтром и сортировкой.
class StudioScreen extends StatefulWidget {
  final StudyController controller;
  const StudioScreen({super.key, required this.controller});
  @override
  State<StudioScreen> createState() => _StudioScreenState();
}

class _StudioScreenState extends State<StudioScreen> {
  String section = 'writing', status = 'all', query = '', order = 'newest';
  Future<void> openNew(Json test) async {
    try {
      final run = await widget.controller.create(test['id']);
      if (!mounted) return;
      await open(run);
    } catch (e) {
      if (mounted) notice(context, e.toString());
    }
  }

  Future<void> open(Json run) => Navigator.of(context).push(
    MaterialPageRoute(
      builder: (_) =>
          EditorScreen(controller: widget.controller, initialRun: run),
    ),
  );
  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    final runs = c.snapshot!.runs
        .where(
          (r) =>
              (status == 'all' ||
                  (status == 'draft'
                      ? r['submitted_at'] == null
                      : r['submitted_at'] != null)) &&
              '${r['title']} ${r['text']}'.toLowerCase().contains(
                query.trim().toLowerCase(),
              ),
        )
        .toList();
    runs.sort(
      (a, b) => order == 'title'
          ? a['title'].toString().compareTo(b['title'].toString())
          : b['started_at'].toString().compareTo(a['started_at'].toString()),
    );
    return pageList([
      heading('IELTS Studio', 'Практика, которая остаётся с тобой'),
      Wrap(
        spacing: 8,
        children: [
          for (final s in ['writing', 'reading', 'listening', 'speaking'])
            ChoiceChip(
              label: Text(s[0].toUpperCase() + s.substring(1)),
              selected: section == s,
              onSelected: (_) => setState(() => section = s),
            ),
        ],
      ),
      const SizedBox(height: 12),
      for (final test in c.snapshot!.tests.where(
        (t) => t['section'] == section,
      ))
        panel(
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                test['title'],
                style: const TextStyle(
                  fontSize: 21,
                  fontWeight: FontWeight.w600,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                '${(test['duration_seconds'] as num) ~/ 60} минут · учебная тренировка',
              ),
              const SizedBox(height: 14),
              FilledButton.icon(
                key: Key('start-${test['id']}'),
                onPressed: c.busy || c.offline ? null : () => openNew(test),
                icon: const Icon(Icons.add),
                label: const Text('Новая работа'),
              ),
            ],
          ),
        ),
      const SizedBox(height: 12),
      heading('Мои работы', 'До 200 последних работ из общей базы'),
      TextField(
        decoration: const InputDecoration(
          labelText: 'Поиск по работам',
          prefixIcon: Icon(Icons.search),
        ),
        onChanged: (v) => setState(() => query = v),
      ),
      const SizedBox(height: 12),
      Wrap(
        spacing: 8,
        children: [
          for (final e in {
            'all': 'Все',
            'draft': 'Черновики',
            'done': 'Завершённые',
          }.entries)
            ChoiceChip(
              label: Text(e.value),
              selected: status == e.key,
              onSelected: (_) => setState(() => status = e.key),
            ),
        ],
      ),
      DropdownButtonFormField(
        initialValue: order,
        isExpanded: true,
        decoration: const InputDecoration(labelText: 'Порядок работ'),
        items: const [
          DropdownMenuItem(value: 'newest', child: Text('Сначала новые')),
          DropdownMenuItem(value: 'title', child: Text('По названию')),
        ],
        onChanged: (v) => setState(() => order = v!),
      ),
      const SizedBox(height: 12),
      if (runs.isEmpty)
        panel(
          const Text(
            'Пока нет подходящих работ. Начни тренировку или измени фильтр.',
          ),
        ),
      for (final run in runs)
        Card(
          child: ListTile(
            contentPadding: const EdgeInsets.all(16),
            leading: Icon(
              run['submitted_at'] == null
                  ? Icons.edit_outlined
                  : Icons.task_alt,
              color: academyAccent,
            ),
            title: Text(run['title']),
            subtitle: Text(
              '${run['submitted_at'] == null ? 'Черновик' : 'Завершено'} · ${run['started_at'].toString().substring(0, 10)}',
            ),
            trailing: const Icon(Icons.chevron_right),
            onTap: () => open(run),
          ),
        ),
    ]);
  }
}
