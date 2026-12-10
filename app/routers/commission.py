"""Состав ГЭК и реквизиты заседания (дата, секретарь). Изменяет только администратор."""
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select

from app.database.db import get_session
from app.database.models import AppUser, CommissionMember, GekSettings
from app.schemas import CommissionRead, CommissionUpdate, MemberRead
from app.services import auth

router = APIRouter(prefix="/api/commission", tags=["commission"])
DB = Annotated[Session, Depends(get_session)]


def settings_row(session: Session) -> GekSettings:
    row = session.get(GekSettings, 1)
    if row is None:
        row = GekSettings(id=1)
        session.add(row)
        session.flush()
    return row


def read(session: Session) -> CommissionRead:
    settings = settings_row(session)
    members = session.exec(select(CommissionMember).order_by(CommissionMember.position)).all()
    accounts = {u.member_id: u for u in session.exec(select(AppUser).where(AppUser.member_id.is_not(None))).all()}
    return CommissionRead(
        session_date=settings.session_date, secretary_name=settings.secretary_name,
        commission_title=settings.commission_title,
        members=[MemberRead(id=m.id, position=m.position, full_name=m.full_name, title=m.title,
                            account_id=accounts[m.id].id if m.id in accounts else None,
                            account_username=accounts[m.id].username if m.id in accounts else None)
                 for m in members])


@router.get("", response_model=CommissionRead)
def get_commission(session: DB, user: Annotated[AppUser, Depends(auth.required_user)]):
    return read(session)


@router.patch("", response_model=CommissionRead)
def update_commission(payload: CommissionUpdate, session: DB,
                      admin: Annotated[AppUser, Depends(auth.required_admin)]):
    """Замена примерных ФИО на реальный состав ГЭК перед печатью протоколов."""
    settings = settings_row(session)
    for field in ("session_date", "secretary_name", "commission_title"):
        if field in payload.model_fields_set and getattr(payload, field) is not None:
            setattr(settings, field, getattr(payload, field))
    if payload.members is not None:
        members = session.exec(select(CommissionMember).order_by(CommissionMember.position)).all()
        if len(members) != len(payload.members):
            raise HTTPException(409, f"В базе {len(members)} мест в комиссии, передано {len(payload.members)}")
        for member, change in zip(members, payload.members):
            member.full_name = change.full_name
            session.add(member)
    session.add(settings)
    session.commit()
    return read(session)
