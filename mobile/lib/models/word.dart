import 'json.dart';

const skills = {
  'listening': 'Listening',
  'reading': 'Reading',
  'writing': 'Writing',
  'speaking': 'Speaking',
};
const levels = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];

/// Слово из личного словаря IELTS (ресурс /api/words).
class Word {
  final int? id;
  final String term;
  final String translation;
  final String example;
  final String skill;
  final String level;
  final int difficulty;
  final bool isLearned;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  const Word({
    this.id,
    required this.term,
    required this.translation,
    this.example = '',
    this.skill = 'reading',
    this.level = 'B1',
    this.difficulty = 3,
    this.isLearned = false,
    this.createdAt,
    this.updatedAt,
  });

  factory Word.fromJson(Json json) => Word(
    id: json['id'] as int?,
    term: json['term'] as String,
    translation: json['translation'] as String,
    example: (json['example'] ?? '') as String,
    skill: json['skill'] as String,
    level: json['level'] as String,
    difficulty: json['difficulty'] as int,
    isLearned: json['is_learned'] as bool,
    createdAt: DateTime.tryParse('${json['created_at']}'),
    updatedAt: DateTime.tryParse('${json['updated_at']}'),
  );

  /// Тело запроса POST: без id и системных дат.
  Json toRequest() => {
    'term': term.trim(),
    'translation': translation.trim(),
    'example': example.trim(),
    'skill': skill,
    'level': level,
    'difficulty': difficulty,
    'is_learned': isLearned,
  };

  /// Тело PATCH: только изменённые поля.
  Json changesFrom(Word original) {
    final now = toRequest();
    final before = original.toRequest();
    return {
      for (final key in now.keys)
        if (now[key] != before[key]) key: now[key],
    };
  }

  Json toJson() => {
    ...toRequest(),
    'id': id,
    'created_at': createdAt?.toIso8601String(),
    'updated_at': updatedAt?.toIso8601String(),
  };

  Word copyWith({bool? isLearned}) => Word(
    id: id,
    term: term,
    translation: translation,
    example: example,
    skill: skill,
    level: level,
    difficulty: difficulty,
    isLearned: isLearned ?? this.isLearned,
    createdAt: createdAt,
    updatedAt: updatedAt,
  );
}

/// Параметры поиска, фильтрации и сортировки словаря.
class WordQuery {
  final String search;
  final String skill; // 'all' или навык
  final String status; // all | learning | learned
  final String sortBy; // created_at | term | difficulty
  final bool ascending;

  const WordQuery({
    this.search = '',
    this.skill = 'all',
    this.status = 'all',
    this.sortBy = 'created_at',
    this.ascending = false,
  });

  bool get isDefault =>
      search.trim().isEmpty &&
      skill == 'all' &&
      status == 'all' &&
      sortBy == 'created_at' &&
      !ascending;

  /// Query-параметры для GET /api/words.
  Map<String, String> toParams() => {
    if (search.trim().isNotEmpty) 'search': search.trim(),
    if (skill != 'all') 'skill': skill,
    if (status != 'all') 'is_learned': '${status == 'learned'}',
    'sort_by': sortBy,
    'order': ascending ? 'asc' : 'desc',
    'limit': '200',
  };

  WordQuery copyWith({
    String? search,
    String? skill,
    String? status,
    String? sortBy,
    bool? ascending,
  }) => WordQuery(
    search: search ?? this.search,
    skill: skill ?? this.skill,
    status: status ?? this.status,
    sortBy: sortBy ?? this.sortBy,
    ascending: ascending ?? this.ascending,
  );
}
