import 'json.dart';

/// Снимок учебной библиотеки для офлайн-режима (уроки, тесты IELTS, работы).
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
