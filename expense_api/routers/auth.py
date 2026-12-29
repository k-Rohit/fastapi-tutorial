from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from expense_api.core.models import Token
from expense_api.core.security import authenticate_user, create_access_token
from expense_api.deps import SessionDep

router = APIRouter(prefix="/api/v1/auth")

@router.post("/token",response_model=Token)
async def login_for_access_token(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep):
    user = await authenticate_user(email=form_data.username,password=form_data.password, session=session)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Username or password is incorrect",
            headers={"WWW-Authenticate": "Bearer"})
    access_token = create_access_token(
        data={"sub": str(user.id)})
    return Token(access_token=access_token, token_type="bearer")
    
    