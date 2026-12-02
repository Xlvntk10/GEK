typedef Json = Map<String, dynamic>;

class StudySnapshot {
  final Json dashboard;
  final List<Json> lessons;
  final List<Json> tests;
  final List<Json> runs;
  final Map<String, Json> lessonDetails;
  final Map<String, Json> testDetails;
  final DateTime savedAt;

  StudySnapshot({
    required this.dashboard,
    required this.lessons,
    required this.tests,
    required this.runs,
    required this.lessonDetails,
    required this.testDetails,
    required this.savedAt,
  });

  factory StudySnapshot.fromJson(Json value) => StudySnapshot(
    dashboard: Map<String, dynamic>.from(value['dashboard']),
    lessons: jsonList(value['lessons']),
    tests: jsonList(value['tests']),
    runs: jsonList(value['runs']),
    lessonDetails: Map<String, dynamic>.from(
      value['lessonDetails'],
    ).map((key, value) => MapEntry(key, Map<String, dynamic>.from(value))),
    testDetails: Map<String, dynamic>.from(
      value['testDetails'],
    ).map((key, value) => MapEntry(key, Map<String, dynamic>.from(value))),
    savedAt: DateTime.parse(value['savedAt']),
  );
  Json toJson() => {
    'dashboard': dashboard,
    'lessons': lessons,
    'tests': tests,
    'runs': runs,
    'lessonDetails': lessonDetails,
    'testDetails': testDetails,
    'savedAt': savedAt.toIso8601String(),
  };
}

List<Json> jsonList(dynamic value) =>
    (value as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();

class Validation {
  static String? name(String? value) {
    if (value == null || value.trim().isEmpty) return 'Введите имя';
    if (value.trim().length > 40) return 'Не более 40 символов';
    return null;
  }

  static String? apiUrl(String? value) {
    final uri = Uri.tryParse(value?.trim() ?? '');
    if (uri == null ||
        !['http', 'https'].contains(uri.scheme) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        (uri.path.isNotEmpty && uri.path != '/')) {
      return 'Адрес сервера: http://10.0.2.2:8017';
    }
    return null;
  }

  static String? essay(String value, {bool submitting = false}) {
    if (submitting && value.trim().isEmpty) {
      return 'Напишите ответ перед завершением';
    }
    if (value.length > 20000) return 'Не более 20 000 символов';
    return null;
  }

  static String? answer(String value, List<dynamic> options) {
    if (value.length > 500) return 'Не более 500 символов';
    if (options.isNotEmpty && value.isNotEmpty && !options.contains(value)) {
      return 'Выберите предложенный вариант';
    }
    return null;
  }
}

List<Json> filterLessons(
  List<Json> items,
  String query,
  String subject,
  String sort,
) {
  final q = query.trim().toLowerCase();
  final result = items
      .where(
        (l) =>
            (subject == 'all' || l['subject'] == subject) &&
            '${l['title']} ${l['summary']} ${l['topic']}'
                .toLowerCase()
                .contains(q),
      )
      .toList();
  result.sort(
    (a, b) => switch (sort) {
      'title' => a['title'].toString().compareTo(b['title'].toString()),
      'duration' => (a['duration_minutes'] as num).compareTo(
        b['duration_minutes'] as num,
      ),
      _ => (a['position'] as num).compareTo(b['position'] as num),
    },
  );
  return result;
}
