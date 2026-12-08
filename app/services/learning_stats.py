"""Автоматические расчёты показателей обучения (формулы описаны в CALCULATIONS.md).

Все функции чистые: получают уже выбранные из базы строки и возвращают числа.
Поэтому один и тот же расчёт используют API словаря, панель администратора и
Dashboard, а unit-тесты проверяют формулы без сервера.
"""
from collections import Counter
from typing import Iterable, Optional

from app.database.models import LEVELS, SKILLS


def percent(part: int, total: int) -> Optional[float]:
    """Доля в процентах с одним знаком после запятой; при total = 0 — None (данных нет)."""
    return round(part / total * 100, 1) if total else None


def answer_stats(correct: int, total: int) -> dict:
    """Правильные и неправильные ответы: incorrect = total − correct, проценты в сумме дают 100."""
    incorrect = max(0, total - correct)
    return dict(answers=total, correct=correct, incorrect=incorrect,
                correct_percent=percent(correct, total), incorrect_percent=percent(incorrect, total))


def word_stats(words: Iterable) -> dict:
    """Прогресс по словарю: изучено / осталось / процент, разбивка по навыкам и уровням.

    words — объекты с полями is_learned, skill, level, difficulty (StudyWord).
    """
    rows = list(words)
    total = len(rows)
    learned = sum(1 for w in rows if w.is_learned)
    by_skill, by_level = Counter(), Counter()
    learned_skill, learned_level = Counter(), Counter()
    for w in rows:
        by_skill[w.skill] += 1
        by_level[w.level] += 1
        if w.is_learned:
            learned_skill[w.skill] += 1
            learned_level[w.level] += 1
    return dict(
        total=total, learned=learned, remaining=total - learned,
        learned_percent=percent(learned, total) or 0.0,
        average_difficulty=round(sum(w.difficulty for w in rows) / total, 2) if total else None,
        by_skill=[dict(skill=s, total=by_skill[s], learned=learned_skill[s],
                       learned_percent=percent(learned_skill[s], by_skill[s])) for s in SKILLS],
        by_level=[dict(level=lv, total=by_level[lv], learned=learned_level[lv],
                       learned_percent=percent(learned_level[lv], by_level[lv])) for lv in LEVELS],
    )


def task_success(completed: int, overdue: int) -> dict:
    """Успешность выполнения заданий плана: выполненные / (выполненные + просроченные).

    Будущие задания ещё нельзя ни выполнить, ни провалить, поэтому в знаменатель не входят.
    """
    due = completed + overdue
    return dict(completed=completed, overdue=overdue, success_percent=percent(completed, due))


def srs_stats(total_cards: int, boxes: list[int], reviews: int, correct_reviews: int, mastered_box: int = 5) -> dict:
    """Словарь интервального повторения: слово «изучено», когда дошло до последнего этапа (box = 5)."""
    learned = sum(1 for b in boxes if b >= mastered_box)
    return dict(total=total_cards, in_review=len(boxes), learned=learned, remaining=total_cards - learned,
                learned_percent=percent(learned, total_cards) or 0.0,
                review_accuracy=percent(correct_reviews, reviews), reviews=reviews)
