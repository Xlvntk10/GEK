import '../models/models.dart';

/// Поиск + фильтр по предмету + сортировка уроков (не изменяет исходный список).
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

/// Локальная версия фильтров /api/words — используется в офлайн-режиме
/// над сохранённой копией словаря.
List<Word> filterWords(List<Word> items, WordQuery query) {
  final q = query.search.trim().toLowerCase();
  final result = items
      .where(
        (w) =>
            (query.skill == 'all' || w.skill == query.skill) &&
            (query.status == 'all' ||
                w.isLearned == (query.status == 'learned')) &&
            '${w.term} ${w.translation} ${w.example}'.toLowerCase().contains(q),
      )
      .toList();
  int compare(Word a, Word b) => switch (query.sortBy) {
    'term' => a.term.toLowerCase().compareTo(b.term.toLowerCase()),
    'difficulty' => a.difficulty.compareTo(b.difficulty),
    _ => (a.createdAt ?? DateTime(0)).compareTo(b.createdAt ?? DateTime(0)),
  };
  result.sort((a, b) => query.ascending ? compare(a, b) : compare(b, a));
  return result;
}
