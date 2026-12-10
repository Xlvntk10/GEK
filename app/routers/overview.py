"""Сводка для главного экрана сайта и мобильного приложения."""
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from app.database.db import get_session
from app.database.models import AppUser, Defense, GekSettings, StudyGroup
from app.routers.defenses import commission, to_read
from app.services import auth, gek

router = APIRouter(prefix="/api/overview", tags=["overview"])


@router.get("")
def overview(session: Annotated[Session, Depends(get_session)],
             user: Annotated[AppUser, Depends(auth.required_user)]):
    """Ход заседания по всем группам и то, что ждёт текущего пользователя."""
    members = commission(session)
    groups = {g.id: g.name for g in session.exec(select(StudyGroup)).all()}
    defenses = session.exec(select(Defense).order_by(Defense.group_id, Defense.order_no)).all()
    cards = [to_read(d, members, groups.get(d.group_id, "")) for d in defenses]
    done = [c for c in cards if c.final_grade is not None]
    my_member = user.member_id
    awaiting_me = [c for c in cards if my_member and c.status in gek.SCORABLE and c.final_grade is None
                   and not any(s.member_id == my_member and s.value is not None for s in c.scores)]
    ready_to_confirm = [c for c in cards if c.final_grade is None and c.status in gek.SCORABLE
                        and c.scored == c.members_total and c.members_total]
    settings = session.get(GekSettings, 1) or GekSettings()
    return {
        "user": auth.public_user(user),
        "role_name": auth.ROLE_NAMES[user.role],
        "session_date": settings.session_date,
        "groups": len(groups),
        "total": len(cards),
        "completed": len(done),
        "remaining": len(cards) - len(done),
        "skipped": sum(c.status == "skipped" for c in cards),
        "progress_percent": gek.percent(len(done), len(cards)) or 0.0,
        "protocols": sum(c.protocol_number is not None for c in cards),
        "average_final_grade": gek.average(c.final_grade for c in done),
        "current": [c.model_dump(include={"id", "group_id", "group_name", "student_name", "assessment_name",
                                          "topic", "scored", "members_total", "average"})
                    for c in cards if c.status == "current"],
        "awaiting_my_score": [c.model_dump(include={"id", "group_name", "student_name", "status"})
                              for c in awaiting_me],
        "ready_to_confirm": [c.model_dump(include={"id", "group_name", "student_name", "average",
                                                   "suggested_grade_name"}) for c in ready_to_confirm],
    }
