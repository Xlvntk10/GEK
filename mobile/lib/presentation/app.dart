import 'dart:async';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import '../domain/models.dart';
import '../domain/study_controller.dart';

const academyGreen = Color(0xff456c43);
const academyBackground = Color(0xfff7f8fa);
const academyHero = Color(0xffeaf0e3);

class AcademyApp extends StatefulWidget {
  final StudyController controller;
  const AcademyApp({super.key, required this.controller});
  @override
  State<AcademyApp> createState() => _AcademyAppState();
}

class _AcademyAppState extends State<AcademyApp> with WidgetsBindingObserver {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && widget.controller.selected) {
      unawaited(widget.controller.refresh());
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'Academy AI',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      useMaterial3: true,
      scaffoldBackgroundColor: academyBackground,
      colorScheme: ColorScheme.fromSeed(
        seedColor: academyGreen,
        primary: academyGreen,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: academyBackground,
        centerTitle: false,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(48, 48),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
        ),
      ),
      cardTheme: CardThemeData(
        color: Colors.white,
        elevation: 0,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
      ),
    ),
    home: AnimatedBuilder(
      animation: widget.controller,
      builder: (_, _) => widget.controller.selected
          ? HomeShell(controller: widget.controller)
          : ProfileChoice(controller: widget.controller),
    ),
  );
}

class ProfileChoice extends StatefulWidget {
  final StudyController controller;
  const ProfileChoice({super.key, required this.controller});
  @override
  State<ProfileChoice> createState() => _ProfileChoiceState();
}

class _ProfileChoiceState extends State<ProfileChoice> {
  final form = GlobalKey<FormState>();
  late final name = TextEditingController(text: widget.controller.name);
  String? error;
  @override
  void dispose() {
    name.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 440),
            child: Form(
              key: form,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Icon(
                    Icons.auto_stories_rounded,
                    color: academyGreen,
                    size: 64,
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'Academy AI',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 34, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 12),
                  const Text(
                    'Маленький шаг.\nБольшое будущее.',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 24),
                  ),
                  const SizedBox(height: 28),
                  const Text('Английский, Python и IELTS — в твоём ритме.'),
                  const SizedBox(height: 24),
                  TextFormField(
                    key: const Key('profile-name'),
                    controller: name,
                    validator: Validation.name,
                    maxLength: 40,
                    textInputAction: TextInputAction.done,
                    decoration: const InputDecoration(
                      labelText: 'Как к тебе обращаться?',
                    ),
                  ),
                  const SizedBox(height: 12),
                  FilledButton.icon(
                    key: const Key('enter-profile'),
                    onPressed: widget.controller.busy
                        ? null
                        : () async {
                            if (!form.currentState!.validate()) return;
                            try {
                              await widget.controller.select(name.text);
                            } catch (e) {
                              if (mounted) setState(() => error = e.toString());
                            }
                          },
                    icon: const Icon(Icons.arrow_forward),
                    label: const Text('Открыть мой профиль'),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'Локальный профиль',
                    style: TextStyle(fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'Имя используется на этом устройстве. Учебные данные общие с локальным сайтом на компьютере. Выбор имени не создаёт отдельный аккаунт.',
                  ),
                  if (error ?? widget.controller.error
                      case final String message) ...[
                    const SizedBox(height: 16),
                    Text(
                      message,
                      style: TextStyle(
                        color: Theme.of(context).colorScheme.error,
                      ),
                    ),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class HomeShell extends StatefulWidget {
  final StudyController controller;
  const HomeShell({super.key, required this.controller});
  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int index = 0;
  @override
  Widget build(BuildContext context) {
    final c = widget.controller;
    final snapshot = c.snapshot;
    return Scaffold(
      appBar: AppBar(
        title: const Text(
          'Academy AI',
          style: TextStyle(fontWeight: FontWeight.w700),
        ),
        actions: [
          IconButton(
            tooltip: 'Обновить данные',
            onPressed: c.busy ? null : c.refresh,
            icon: const Icon(Icons.sync),
          ),
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            if (c.busy) const LinearProgressIndicator(minHeight: 3),
            if (c.offline || c.error != null || c.storageWarning != null)
              Container(
                width: double.infinity,
                color: const Color(0xfffff5d8),
                padding: const EdgeInsets.all(12),
                child: Text(
                  c.offline
                      ? 'Нет связи с сервером. Сохранённые данные доступны для чтения.'
                      : c.error ?? c.storageWarning!,
                ),
              ),
            Expanded(
              child: snapshot == null
                  ? Center(
                      child: Padding(
                        padding: const EdgeInsets.all(24),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            const Icon(
                              Icons.cloud_off,
                              size: 48,
                              color: academyGreen,
                            ),
                            const SizedBox(height: 16),
                            Text(
                              c.busy
                                  ? 'Загружаем учебную библиотеку…'
                                  : 'Пока нет сохранённых данных. Запусти сервер Academy AI на компьютере.',
                            ),
                            const SizedBox(height: 16),
                            FilledButton(
                              onPressed: c.busy ? null : c.refresh,
                              child: const Text('Повторить'),
                            ),
                            TextButton(
                              onPressed: c.signOut,
                              child: const Text('К выбору профиля'),
                            ),
                          ],
                        ),
                      ),
                    )
                  : switch (index) {
                      0 => DashboardPage(
                        controller: c,
                        navigate: (i) => setState(() => index = i),
                      ),
                      1 => LessonsPage(controller: c),
                      2 => StudioPage(controller: c),
                      _ => ProfilePage(controller: c),
                    },
            ),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: (i) => setState(() => index = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home),
            label: 'Главная',
          ),
          NavigationDestination(
            icon: Icon(Icons.menu_book_outlined),
            label: 'Уроки',
          ),
          NavigationDestination(icon: Icon(Icons.edit_note), label: 'IELTS'),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            label: 'Профиль',
          ),
        ],
      ),
    );
  }
}

Widget pageList(List<Widget> children) => Align(
  alignment: Alignment.topCenter,
  child: ConstrainedBox(
    constraints: const BoxConstraints(maxWidth: 760),
    child: ListView(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
      children: children,
    ),
  ),
);
Widget heading(String title, [String? subtitle]) => Padding(
  padding: const EdgeInsets.only(bottom: 20),
  child: Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(
        title,
        style: const TextStyle(fontSize: 27, fontWeight: FontWeight.w700),
      ),
      if (subtitle != null) ...[
        const SizedBox(height: 8),
        Text(subtitle, style: const TextStyle(color: Color(0xff647069))),
      ],
    ],
  ),
);
Widget panel(Widget child, {Color? color}) => Card(
  color: color,
  margin: const EdgeInsets.only(bottom: 14),
  child: Padding(padding: const EdgeInsets.all(20), child: child),
);
void notice(BuildContext context, String message) {
  ScaffoldMessenger.of(context).hideCurrentSnackBar();
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
}

class DashboardPage extends StatelessWidget {
  final StudyController controller;
  final void Function(int) navigate;
  const DashboardPage({
    super.key,
    required this.controller,
    required this.navigate,
  });
  @override
  Widget build(BuildContext context) {
    final d = controller.snapshot!.dashboard;
    return RefreshIndicator(
      onRefresh: controller.refresh,
      child: pageList([
        heading(
          'Привет, ${controller.name}!',
          'Твой учебный маршрут продолжается',
        ),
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
                'Открой урок, повтори тему или продолжи свою работу IELTS.',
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
            metric('Опыт', '${d['total_xp']} XP', Icons.bolt),
            metric(
              'Серия',
              '${d['current_streak']} дн.',
              Icons.local_fire_department_outlined,
            ),
            metric('Уроки', '${d['completed_lessons']}', Icons.task_alt),
          ],
        ),
        const SizedBox(height: 22),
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
                onPressed: () => navigate(2),
                child: const Text('Открыть IELTS Studio →'),
              ),
            ],
          ),
        ),
        Text(
          'Копия обновлена: ${controller.snapshot!.savedAt.toLocal().toString().substring(0, 16)}',
          style: const TextStyle(fontSize: 12, color: Color(0xff647069)),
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

class LessonsPage extends StatefulWidget {
  final StudyController controller;
  const LessonsPage({super.key, required this.controller});
  @override
  State<LessonsPage> createState() => _LessonsPageState();
}

class _LessonsPageState extends State<LessonsPage> {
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
      heading(
        'Моя библиотека',
        'Английский и Python. Теория всегда под рукой.',
      ),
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
          DropdownMenuItem(
            value: 'position',
            child: Text('По учебному порядку'),
          ),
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
                style: const TextStyle(color: academyGreen),
              ),
              const SizedBox(height: 8),
              Text(
                item['title'],
                style: const TextStyle(
                  fontSize: 22,
                  fontWeight: FontWeight.w600,
                ),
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
                    builder: (_) => LessonPage(
                      lesson: widget
                          .controller
                          .snapshot!
                          .lessonDetails[item['slug']]!,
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

class LessonPage extends StatelessWidget {
  final Json lesson;
  const LessonPage({super.key, required this.lesson});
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
                  style: const TextStyle(
                    fontSize: 21,
                    fontWeight: FontWeight.w600,
                  ),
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

class StudioPage extends StatefulWidget {
  final StudyController controller;
  const StudioPage({super.key, required this.controller});
  @override
  State<StudioPage> createState() => _StudioPageState();
}

class _StudioPageState extends State<StudioPage> {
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
          EditorPage(controller: widget.controller, initialRun: run),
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
              color: academyGreen,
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

class EditorPage extends StatefulWidget {
  final StudyController controller;
  final Json initialRun;
  const EditorPage({
    super.key,
    required this.controller,
    required this.initialRun,
  });
  @override
  State<EditorPage> createState() => _EditorPageState();
}

class _EditorPageState extends State<EditorPage> {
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
            child: pageList([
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

class ProfilePage extends StatelessWidget {
  final StudyController controller;
  const ProfilePage({super.key, required this.controller});
  @override
  Widget build(BuildContext context) {
    final d = controller.snapshot!.dashboard;
    return pageList([
      heading('Мой профиль', 'Учебный прогресс Academy AI'),
      panel(
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const CircleAvatar(
              radius: 28,
              backgroundColor: Color(0xffefedf9),
              child: Icon(Icons.person_outline, size: 30),
            ),
            const SizedBox(height: 16),
            Text(
              controller.name,
              style: const TextStyle(fontSize: 25, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 8),
            const Text('Локальный учебный профиль'),
            Text('Уровень ${d['level']} · ${d['level_title']}'),
            Text('Всего опыта: ${d['total_xp']} XP'),
            Text('Завершено уроков: ${d['completed_lessons']}'),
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
              color: academyGreen,
            ),
            title: Text(a['title']),
            subtitle: Text(
              '${a['description']}\n${a['progress']} / ${a['target']}',
            ),
          ),
        ),
      const SizedBox(height: 20),
      panel(
        const Text(
          'Приложение и локальный сайт используют одну базу. Изменения появляются после обновления; приложение проверяет данные каждые 30 секунд и при возвращении на экран.',
        ),
      ),
      OutlinedButton.icon(
        onPressed: controller.busy ? null : controller.refresh,
        icon: const Icon(Icons.sync),
        label: const Text('Обновить с сервера'),
      ),
      TextButton(
        onPressed: controller.signOut,
        child: const Text('Сменить отображаемое имя'),
      ),
    ]);
  }
}
