"""Unit-тесты формул (CALCULATIONS.md): средний балл, рекомендуемая оценка, проценты, статистика."""
import pytest

from app.services import gek


@pytest.mark.parametrize("values,expected", [
    ([5, 5, 4, 5, 5], 4.8), ([4, 4, 4, 4, 4], 4.0), ([2, 2, 3, 5, 5], 3.4), ([5, 4, None, None, None], 4.5),
    ([None, None], None), ([], None), ([5, 4, 4], 4.33),
])
def test_average(values, expected):
    assert gek.average(values) == expected


@pytest.mark.parametrize("avg,grade", [
    (5.0, 5), (4.5, 5), (4.49, 4), (3.5, 4), (3.49, 3), (2.5, 3), (2.49, 2), (2.0, 2), (None, None),
])
def test_suggested_grade_boundaries(avg, grade):
    assert gek.suggested_grade(avg) == grade


@pytest.mark.parametrize("part,total,expected", [(1, 3, 33.3), (0, 5, 0.0), (5, 5, 100.0), (1, 0, None)])
def test_percent(part, total, expected):
    assert gek.percent(part, total) == expected


def test_decision_text_for_project_and_exam():
    assert gek.decision_text("project", 5, "А") == "Признать, что студент(ка) А защитил(а) дипломный проект с оценкой «отлично»."
    assert "не сдал(а) государственный экзамен" in gek.decision_text("exam", 2, "Б")
    assert "сдал(а) государственный экзамен с оценкой «удовлетворительно»" in gek.decision_text("exam", 3, "В")


def card(status, final=None, avg=None, scores=(), kind="project", protocol=None):
    return {"status": status, "final_grade": final, "average": avg, "assessment_type": kind,
            "protocol_number": protocol, "scores": [{"member_id": m, "value": v} for m, v in scores]}


def test_statistics_quality_success_and_member_averages():
    members = [{"id": 1, "position": 0, "full_name": "Председатель"}, {"id": 2, "position": 1, "full_name": "Член"}]
    defenses = [card("done", 5, 4.8, [(1, 5), (2, 4)], protocol=1), card("done", 4, 4.0, [(1, 4), (2, 4)]),
                card("done", 2, 2.2, [(1, 2), (2, 3)], kind="exam"), card("skipped", None, 4.0, [(1, 4)]),
                card("waiting")]
    stats = gek.statistics(defenses, members)
    assert stats["total"] == 5 and stats["completed"] == 3 and stats["remaining"] == 2
    assert stats["by_status"] == {"waiting": 1, "current": 0, "skipped": 1, "done": 3}
    assert stats["by_type"] == {"project": 4, "exam": 1}
    assert stats["grades"] == {"5": 1, "4": 1, "3": 0, "2": 1}
    assert stats["quality_percent"] == 66.7 and stats["success_percent"] == 66.7
    assert stats["average_final_grade"] == 3.67 and stats["progress_percent"] == 60.0
    assert stats["protocols"] == 1 and stats["average_score"] == 3.75
    assert stats["per_member"][0] == {"member_id": 1, "position": 0, "full_name": "Председатель", "scores": 4,
                                      "average": 3.75}


def test_statistics_of_empty_group_has_no_division_by_zero():
    stats = gek.statistics([], [])
    assert stats["total"] == 0 and stats["progress_percent"] == 0.0
    assert stats["quality_percent"] is None and stats["average_final_grade"] is None
