/// JSON-объект, как его возвращает FastAPI.
typedef Json = Map<String, dynamic>;

List<Json> jsonList(dynamic value) =>
    (value as List).map((e) => Map<String, dynamic>.from(e as Map)).toList();
