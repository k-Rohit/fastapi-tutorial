from fastapi import APIRouter, Depends
from sqlmodel import select

from expense_api.core.models import UserResponse
from expense_api.db.models import User
from expense_api.deps import SessionDep, require_admin

router = APIRouter(prefix="/api/v1/admin",dependencies=[Depends(require_admin)])

@router.get("/users", response_model=list[UserResponse])
async def list_users(session: SessionDep):
    users =  (await session.exec(select(User))).all()
    return [UserResponse(user_id=user.id,email=user.email) for user in users]