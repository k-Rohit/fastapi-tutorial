from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.exc import IntegrityError
from sqlmodel.ext.asyncio.session import AsyncSession

from expense_api.core.models import (
    UserCreate,
    UserResponse,
)
from expense_api.db.models import User
from expense_api.db.session import get_session
from expense_api.utils import hash_password

SessionDep = Annotated[AsyncSession, Depends(get_session)]
router = APIRouter(prefix="/api/v1/users")

@router.post("/", status_code=status.HTTP_201_CREATED,response_model=UserResponse)
async def create_user(req: UserCreate, session : SessionDep):
    hashed_password = await run_in_threadpool(hash_password, req.password)
    user = User(email=req.email, hashed_password=hashed_password)
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    await session.refresh(user)
    return UserResponse(user_id=user.id,email=user.email)

