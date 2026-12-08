import 'package:flutter_test/flutter_test.dart';
import 'package:academy_ai_mobile/models/models.dart';
import 'package:academy_ai_mobile/utils/filters.dart';

Word w(int id, String term, {String skill = 'reading', int difficulty = 3, bool learned = false}) => Word(
  id: id,
  term: term,
  translation: 'перевод $term',
  skill: skill,
  difficulty: difficulty,
  isLearned: learned,
  createdAt: DateTime.utc(2026, 12, id),
);

void main() {
  test('Word.fromJson / toJson сохраняют все поля', () {
    final json = {
      'id': 7, 'owner_id': 1, 'term': 'resilient', 'translation': 'устойчивый',
      'example': 'Kids are resilient.', 'skill': 'writing', 'level': 'B2',
      'difficulty': 4, 'is_learned': true,
      'created_at': '2026-12-01T10:00:00', 'updated_at': '2026-12-02T10:00:00',
    };
    final word = Word.fromJson(json);
    expect(word.term, 'resilient');
    expect(word.isLearned, isTrue);
    expect(Word.fromJson(word.toJson()).toRequest(), word.toRequest());
    expect(word.toRequest().containsKey('id'), isFalse, reason: 'POST не отправляет id');
  });

  test('wordStats: всего, выучено, процент и разбивка по навыкам', () {
    expect(wordStats(const []).percent, 0);
    expect(wordStats(const []).total, 0);
    final stats = wordStats([
      w(1, 'a', skill: 'writing', learned: true),
      w(2, 'b', skill: 'writing'),
      w(3, 'c', skill: 'listening', learned: true),
      w(4, 'd'),
    ]);
    expect(stats.total, 4);
    expect(stats.learned, 2);
    expect(stats.learning, 2);
    expect(stats.percent, 50);
    expect(stats.bySkill, {'listening': 1, 'reading': 1, 'writing': 2, 'speaking': 0});
  });

  test('changesFrom формирует PATCH только из изменённых полей', () {
    const original = Word(id: 1, term: 'commute', translation: 'поездка', difficulty: 2);
    const changed = Word(term: 'commute', translation: 'поездка на работу', difficulty: 2);
    expect(changed.changesFrom(original), {'translation': 'поездка на работу'});
    expect(original.changesFrom(original), isEmpty);
  });

  test('WordQuery превращается в query-параметры API', () {
    const q = WordQuery(search: ' res ', skill: 'writing', status: 'learned', sortBy: 'term', ascending: true);
    expect(q.toParams(), {
      'search': 'res', 'skill': 'writing', 'is_learned': 'true',
      'sort_by': 'term', 'order': 'asc', 'limit': '200',
    });
    expect(const WordQuery().isDefault, isTrue);
    expect(q.isDefault, isFalse);
  });

  test('filterWords: поиск + фильтр + сортировка вместе, исходный список не меняется', () {
    final items = [
      w(1, 'commute', skill: 'listening', difficulty: 1, learned: true),
      w(2, 'meticulous', skill: 'writing', difficulty: 5),
      w(3, 'abundant', skill: 'writing', difficulty: 2),
    ];
    expect(filterWords(items, const WordQuery(search: 'METIC')).single.term, 'meticulous');
    expect(filterWords(items, const WordQuery(skill: 'writing', sortBy: 'term', ascending: true))
        .map((e) => e.term), ['abundant', 'meticulous']);
    expect(filterWords(items, const WordQuery(status: 'learned')).single.term, 'commute');
    expect(filterWords(items, const WordQuery(sortBy: 'difficulty')).first.term, 'meticulous');
    expect(filterWords(items, const WordQuery()).first.term, 'abundant', reason: 'новые сверху');
    expect(filterWords(items, const WordQuery(search: 'zzz')), isEmpty);
    expect(items.first.term, 'commute');
  });

  test('filterLessons: поиск, предмет и сортировка', () {
    final lessons = <Json>[
      {'title': 'Python lists', 'summary': 'Collections', 'topic': 'lists', 'subject': 'python', 'position': 2, 'duration_minutes': 20},
      {'title': 'English basics', 'summary': 'Grammar', 'topic': 'verbs', 'subject': 'english', 'position': 1, 'duration_minutes': 10},
    ];
    expect(filterLessons(lessons, 'GRAMMAR', 'english', 'title').single['title'], 'English basics');
    expect(filterLessons(lessons, '', 'all', 'duration').first['duration_minutes'], 10);
    expect(filterLessons(lessons, 'unknown', 'all', 'title'), isEmpty);
  });

  test('StudySnapshot переживает сериализацию для офлайн-кеша', () {
    final snapshot = StudySnapshot(
      dashboard: {'total_xp': 40}, lessons: [], tests: [], runs: [],
      lessonDetails: {}, testDetails: {}, savedAt: DateTime.utc(2026, 11, 26),
    );
    expect(StudySnapshot.fromJson(snapshot.toJson()).toJson(), snapshot.toJson());
  });
}
