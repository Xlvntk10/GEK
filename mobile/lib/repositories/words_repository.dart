import '../models/models.dart';
import '../services/api_client.dart';
import '../services/cache_service.dart';

/// CRUD личного словаря через REST API /api/words + офлайн-копия.
class WordsRepository {
  final ApiClient api;
  final CacheService cache;
  WordsRepository(this.api, this.cache);

  static const cachePrefix = 'academy.words.';
  String cacheKey(int userId) =>
      '$cachePrefix${Uri.encodeComponent(api.baseUrl)}.$userId';

  Future<List<Word>> list(WordQuery query) async =>
      jsonList(await api.get('/words', query.toParams()))
          .map(Word.fromJson)
          .toList();

  Future<Word> create(Word word) async => Word.fromJson(
    Map<String, dynamic>.from(await api.post('/words', word.toRequest())),
  );

  Future<Word> update(int id, Json changes) async => Word.fromJson(
    Map<String, dynamic>.from(await api.patch('/words/$id', changes)),
  );

  Future<void> delete(int id) => api.delete('/words/$id');

  List<Word>? readCache(int userId) {
    final value = cache.readJson(cacheKey(userId));
    if (value is! List) return null;
    try {
      return jsonList(value).map(Word.fromJson).toList();
    } catch (_) {
      return null;
    }
  }

  Future<bool> store(int userId, List<Word> words) =>
      cache.writeJson(cacheKey(userId), words.map((w) => w.toJson()).toList());

  Future<void> clearCache() => cache.removePrefix(cachePrefix);
}
