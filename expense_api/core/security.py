from datetime import UTC, datetime, timedelta

import jwt
from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash
from pydantic import EmailStr
from sqlmodel import select

from expense_api.core.config import get_settings
from expense_api.db.models import User
from expense_api.deps import SessionDep

password_hash = PasswordHash.recommended()


def hash_password(password:str):
    return password_hash.hash(password)

def check_password(login_attempt, stored_password):
    return password_hash.verify(login_attempt, stored_password)


def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expires = datetime.now(UTC) + expires_delta
    else:
        expires = datetime.now(UTC) + timedelta(minutes=15)
    to_encode.update({"exp": expires})
    encoded_jwt = jwt.encode(to_encode,get_settings().secret_key.get_secret_value(),algorithm="HS256")
    return encoded_jwt


async def authenticate_user(email: EmailStr, password: str, session: SessionDep):
    user_stmt = select(User).where(User.email == email.lower())
    user = (await session.exec(user_stmt)).first()
    if user is None:
        return None
    if not await run_in_threadpool(check_password,password,user.hashed_password):
        return None
    return user
    
    
    
    
    
    
    
    
    


        