"""Расчёты и правила работы ГЭК. Все формулы описаны в CALCULATIONS.md.

Функции этого модуля не обращаются к HTTP и легко проверяются unit-тестами.

* Средний балл — среднее арифметическое выставленных оценок, округлённое до 2 знаков.
* Рекомендуемая оценка по среднему: ≥ 4,5 — «отлично», ≥ 3,5 — «хорошо»,
  ≥ 2,5 — «удовлетворительно», иначе — «неудовлетворительно». Это только подсказка:
  итог фиксирует председатель по решению комиссии.
* Качество знаний = (отлично + хорошо) / завершённые × 100 %.
* Успеваемость    = (оценки 3, 4, 5) / завершённые × 100 %.
"""
from collections import Counter
from typing import Iterable, Optional

GRADE_NAMES = {5: "Отлично", 4: "Хорошо", 3: "Удовлетворительно", 2: "Неудовлетворительно"}
GRADE_NAMES_KZ = {5: "Өте жақсы", 4: "Жақсы", 3: "Қанағаттанарлық", 2: "Қанағаттанарлықсыз"}
TYPE_NAMES = {"project": "Дипломный проект", "exam": "Государственный экзамен"}
STATUS_NAMES = {"waiting": "В очереди", "current": "Защищается", "skipped": "Пропущен", "done": "Завершён"}
SCORABLE = ("current", "skipped")  # оценивать можно только текущую или пропущенную аттестацию


def percent(part: int, total: int) -> Optional[float]:
    """Доля в процентах с одним знаком; при пустом знаменателе — None (а не деление на ноль)."""
    return round(part * 100 / total, 1) if total else None


def average(values: Iterable[Optional[int]]) -> Optional[float]:
    marks = [value for value in values if value is not None]
    return round(sum(marks) / len(marks), 2) if marks else None


def suggested_grade(avg: Optional[float]) -> Optional[int]:
    if avg is None:
        return None
    if avg >= 4.5:
        return 5
    if avg >= 3.5:
        return 4
    if avg >= 2.5:
        return 3
    return 2


def grade_name(grade: Optional[int]) -> Optional[str]:
    return GRADE_NAMES.get(grade) if grade is not None else None


def decision_text(assessment_type: str, grade: int, student: str) -> str:
    """Формулировка решения комиссии для протокола."""
    passed = grade >= 3
    if assessment_type == "exam":
        verb = "сдал(а) государственный экзамен" if passed else "не сдал(а) государственный экзамен"
    else:
        verb = "защитил(а) дипломный проект" if passed else "не защитил(а) дипломный проект"
    return f"Признать, что студент(ка) {student} {verb} с оценкой «{GRADE_NAMES[grade].lower()}»."


def statistics(defenses: list[dict], members: list[dict]) -> dict:
    """Статистика группы по списку аттестаций (словари с полями status, final_grade, scores…).

    members — состав комиссии [{id, position, full_name}], нужен для средних по каждому члену.
    """
    total = len(defenses)
    status = Counter(d["status"] for d in defenses)
    by_type = Counter(d["assessment_type"] for d in defenses)
    done = [d for d in defenses if d["final_grade"] is not None]
    grades = Counter(d["final_grade"] for d in done)
    quality = grades[5] + grades[4]
    passed = grades[5] + grades[4] + grades[3]
    with_average = [d["average"] for d in defenses if d["average"] is not None]
    per_member = []
    for member in members:
        given = [s["value"] for d in defenses for s in d["scores"]
                 if s["member_id"] == member["id"] and s["value"] is not None]
        per_member.append({"member_id": member["id"], "position": member["position"],
                           "full_name": member["full_name"], "scores": len(given), "average": average(given)})
    return {
        "total": total,
        "by_status": {key: status[key] for key in STATUS_NAMES},
        "by_type": {key: by_type[key] for key in TYPE_NAMES},
        "completed": len(done),
        "remaining": total - len(done),
        "progress_percent": percent(len(done), total) or 0.0,
        "protocols": sum(1 for d in defenses if d["protocol_number"] is not None),
        "grades": {str(grade): grades[grade] for grade in (5, 4, 3, 2)},
        "average_final_grade": average(d["final_grade"] for d in done),
        "average_score": average(with_average) if with_average else None,
        "quality_percent": percent(quality, len(done)),
        "success_percent": percent(passed, len(done)),
        "per_member": per_member,
    }
