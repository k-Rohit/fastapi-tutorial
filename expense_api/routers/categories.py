from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from expense_api.core.models import CategoryCreate
from expense_api.db.models import Category, User
from expense_api.db.session import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/api/v1/categories")

@router.post("/",status_code=status.HTTP_201_CREATED)
async def create_category(req:CategoryCreate ,user_id: UUID, session: SessionDep):
    # check whether user is present or not
    user_stmt = select(User).where(User.id == user_id)
    user = (await session.exec(user_stmt)).first()
    if user:
        category = Category(user_id=user_id,name=req.category_name)
        try:
            session.add(category)
            await session.commit()
        except IntegrityError:
            await session.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This Category already exists!")
        await session.refresh(category)
        return category
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")
    
@router.get("/",status_code=status.HTTP_200_OK)
async def get_categories(user_id: UUID, session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = (await session.exec(user_stmt)).first()
    if user:
        stmt = select(Category).where(Category.user_id == user_id)
        categories = (await session.exec(stmt)).all()
        return categories
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")