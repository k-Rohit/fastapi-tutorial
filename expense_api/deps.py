from __future__ import annotations

from typing import Annotated
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel.ext.asyncio.session import AsyncSession

from expense_api.core.config import get_settings
from expense_api.db.models import User
from expense_api.db.session import get_session

oauth2 = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

async def get_current_user(token: Annotated[str,Depends(oauth2)],session: SessionDep):
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )  
    try:
        payload = jwt.decode(token,get_settings().secret_key.get_secret_value(),algorithms="HS256")
        user_id = UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise credentials_exception
    
    user = await session.get(User, user_id)
    if user is None:
        raise credentials_exception
    return user
    
SessionDep = Annotated[AsyncSession, Depends(get_session)]  
CurrentUserDep = Annotated[User,Depends(get_current_user)]  
