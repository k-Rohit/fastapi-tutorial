from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from expense_api.core.models import (
    UserCreate,
    UserResponse,
)
from expense_api.db.models import User
from expense_api.db.session import get_session
from expense_api.utils import hash_password

SessionDep = Annotated[Session, Depends(get_session)]
router = APIRouter(prefix="/api/v1/users")

@router.post("/", status_code=status.HTTP_201_CREATED,response_model=UserResponse)
def create_user(req: UserCreate, session : SessionDep):
    user = User(email=req.email, hashed_password=hash_password(req.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    session.refresh(user)
    return UserResponse(user_id=user.id,email=user.email)

