"""Создание базы gek.db и начальных данных АРМ секретаря ГЭК (ЛР 2).

    python seed.py                  # состав ГЭК + группа ИС-24 А4 (20 студентов), очередь с начала
    python seed.py --demo-results   # то же + оценки и итоги из учебного примера (для статистики)

Повторный запуск ничего не дублирует: существующие записи остаются как есть.
Студенты, темы и состав комиссии взяты из учебного проекта-примера. Перед официальной
печатью протоколов администратор заменяет ФИО комиссии в разделе «Комиссия».
"""
import argparse
from datetime import date, datetime, timezone

from sqlmodel import Session, select

from app.database.db import engine as default_engine, init_db
from app.database.models import CommissionMember, Defense, GekSettings, Score, StudyGroup

GROUP = "ИС-24 А4"
SPECIALTY = "Информационные системы"
COMMISSION = [
    ("Ахметова С. Б.", "Председатель ГЭК"),
    ("Жарасхан Н. Ж.", "Член комиссии"),
    ("Мусайф М.", "Член комиссии"),
    ("Қайупов Е. К.", "Член комиссии"),
    ("Сұлтанғазиева А. Н.", "Член комиссии"),
]
# ФИО, тема дипломного проекта, руководитель, рецензент.
STUDENTS = [
    ("Кәкеше Ақерке", "Интеллектуальная система анализа учебных результатов", "С. Н. Баймуханов", "Д. К. Омарова"),
    ("Кенжегали Аружан Оралбайкызы", "Веб-платформа мониторинга производственной практики", "А. Р. Жумагалиев", "Л. Е. Нургалиева"),
    ("Қоныс Алина Маратқызы", "Мобильное приложение цифрового кампуса", "Г. Т. Нурпеисова", "Р. А. Садыков"),
    ("Кусымбаев Алан Талгатулы", "Автоматизация учёта ИТ-оборудования предприятия", "М. Б. Ахметов", "К. С. Ибраева"),
    ("Кушкимбаев Саят Кайратович", "Сервис прогнозирования нагрузки контакт-центра", "А. Р. Жумагалиев", "Е. Н. Сулейменов"),
    ("Қабылбек Гүлжан Бақытжанқызы", "Информационная система управления заявками", "Г. Т. Нурпеисова", "Д. К. Омарова"),
    ("Қазымбек Диана Тарғынқызы", "Система электронного документооборота кафедры", "С. Н. Баймуханов", "К. С. Ибраева"),
    ("Қазымов Елдос Мейіржанұлы", "Информационный портал студенческих проектов", "А. Р. Жумагалиев", "Р. А. Садыков"),
    ("Қайырбек Дарина Нұрланқызы", "Система управления учебным расписанием", "Г. Т. Нурпеисова", "Е. Н. Сулейменов"),
    ("Қалдарбек Берік Мұратұлы", "Веб-сервис учёта лабораторного оборудования", "М. Б. Ахметов", "Д. К. Омарова"),
    ("Қалмен Ермек Талғатұлы", "Автоматизированная система приёма заявок", "С. Н. Баймуханов", "К. С. Ибраева"),
    ("Қанатұлы Ернұр", "Мобильный помощник для студентов университета", "А. Р. Жумагалиев", "Р. А. Садыков"),
    ("Қанатұлы Қуат", "Система мониторинга компьютерных классов", "Г. Т. Нурпеисова", "Е. Н. Сулейменов"),
    ("Қасқараубай Бекзат Еркінұлы", "Платформа дистанционного тестирования", "М. Б. Ахметов", "Д. К. Омарова"),
    ("Қаһарман Нұрмұхаммед Ғаниұлы", "Информационная система библиотеки", "С. Н. Баймуханов", "К. С. Ибраева"),
    ("Қойшыбек Алибек Сарымұлы", "Сервис анализа посещаемости занятий", "А. Р. Жумагалиев", "Р. А. Садыков"),
    ("Қуанышқали Азамат Мирасұлы", "Автоматизация работы приёмной комиссии", "Г. Т. Нурпеисова", "Е. Н. Сулейменов"),
    ("Қувандық Арғын Азаматұлы", "Система управления заявками технической поддержки", "М. Б. Ахметов", "Д. К. Омарова"),
    ("Құлмағанбет Әйгерім Мерекекызы", "Веб-приложение для проведения анкетирования", "С. Н. Баймуханов", "К. С. Ибраева"),
    ("Лес Айжан Әспенқызы", "Информационная система сопровождения дипломных проектов", "А. Р. Жумагалиев", "Р. А. Садыков"),
]
# Результаты из учебного примера: (оценки пяти членов, итог или None, статус).
DEMO_RESULTS = {
    1: ([5, 5, 4, 5, 5], 5, "done"), 2: ([5, 4, 5, 4, 4], 4, "done"), 3: ([4, 4, 4, 5, 5], None, "skipped"),
    5: ([2, 2, 3, 5, 5], 3, "done"), 7: ([5, 5, 5, 5, 5], 5, "done"), 8: ([4, 4, 4, 4, 4], 4, "done"),
    10: ([4, 4, 4, 4, 4], 4, "done"), 11: ([4, 4, 4, 4, 4], 4, "done"), 12: ([4, 4, 4, 4, 4], 4, "done"),
}


def seed(target=None, demo_results=False) -> dict:
    target = init_db(target if target is not None else default_engine)
    added = {"members": 0, "groups": 0, "defenses": 0, "scores": 0}
    with Session(target) as session:
        if session.get(GekSettings, 1) is None:
            session.add(GekSettings(id=1, session_date=date.today()))
        if session.exec(select(CommissionMember)).first() is None:
            session.add_all(CommissionMember(position=i, full_name=name, title=title)
                            for i, (name, title) in enumerate(COMMISSION))
            added["members"] = len(COMMISSION)
        group = session.exec(select(StudyGroup).where(StudyGroup.name == GROUP)).first()
        if group is None:
            group = StudyGroup(name=GROUP, specialty=SPECIALTY)
            session.add(group)
            session.flush()
            added["groups"] = 1
            for number, (name, topic, supervisor, reviewer) in enumerate(STUDENTS, start=1):
                session.add(Defense(group_id=group.id, order_no=number, student_name=name, topic=topic,
                                    supervisor=supervisor, reviewer=reviewer,
                                    status="current" if number == 1 else "waiting"))
            added["defenses"] = len(STUDENTS)
        session.commit()
        if demo_results:
            added["scores"] = load_demo_results(session, group)
    return added


def load_demo_results(session: Session, group: StudyGroup) -> int:
    """Оценки и итоги из примера — только для ещё не оценённых аттестаций группы."""
    members = session.exec(select(CommissionMember).order_by(CommissionMember.position)).all()
    defenses = {d.order_no: d for d in session.exec(select(Defense).where(Defense.group_id == group.id)).all()}
    now, added = datetime.now(timezone.utc), 0
    for order_no, (values, final, status) in DEMO_RESULTS.items():
        defense = defenses.get(order_no)
        if defense is None or defense.final_grade is not None or session.exec(
                select(Score.id).where(Score.defense_id == defense.id)).first() is not None:
            continue
        for member, value in zip(members, values):
            session.add(Score(defense_id=defense.id, member_id=member.id, value=value))
            added += 1
        defense.status, defense.final_grade = status, final
        defense.confirmed_at = now if final else None
        session.add(defense)
    session.flush()
    # Текущим становится первый незавершённый по очереди, если текущего нет.
    rows = sorted(defenses.values(), key=lambda d: d.order_no)
    if not any(d.status == "current" for d in rows):
        first = next((d for d in rows if d.status == "waiting"), None)
        if first:
            first.status = "current"
            session.add(first)
    session.commit()
    return added


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--demo-results", action="store_true", help="загрузить оценки и итоги из учебного примера")
    result = seed(demo_results=parser.parse_args().demo_results)
    print("Готово. Добавлено: членов комиссии — {members}, групп — {groups}, аттестаций — {defenses}, "
          "оценок — {scores}.".format(**result))
