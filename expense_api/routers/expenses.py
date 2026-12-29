from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from expense_api.core.models import (
    ExpenseCreate,
    ExpenseUpdate,
)
from expense_api.db.models import Category, Expense, User
from expense_api.db.session import get_session

SessionDep = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(prefix="/api/v1/expenses")

async def check_category(user_id: UUID, category: str, session: SessionDep):
    cat_stmt = select(Category).where(Category.name == category, Category.user_id == user_id)
    if (await session.exec(cat_stmt)).first() is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")

@router.get("/",status_code=status.HTTP_200_OK)
async def get_expenses(user_id: UUID ,session : SessionDep, category: str | None = None,
limit: Annotated[int, Query(ge=1, le=100)]=20,
offset: Annotated[int,Query(ge=0)]=0):
    if await session.get(User, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="User not found")
    statement = select(Expense).where(Expense.user_id == user_id)
    if category:
        statement = statement.where(Expense.category == category)
    return (await session.exec(statement.offset(offset).limit(limit))).all()

@router.get("/{expense_id}",status_code=status.HTTP_200_OK)
async def get_expense(expense_id:UUID, user_id: UUID, session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = (await session.exec(user_stmt)).first()
    if user:
        exp_stmt = select(Expense).where(Expense.expense_id == expense_id, Expense.user_id == user_id)
        expense = (await session.exec(exp_stmt)).first()
        if expense:
            return expense
        else:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="expense not found")
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

@router.post("/",status_code=status.HTTP_201_CREATED)
async def create_expense(req: ExpenseCreate, user_id: UUID, session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = (await session.exec(user_stmt)).first()
    if user:
        await check_category(user_id,category=req.category,session=session)
        expense = Expense(user_id=user_id,category=req.category,amount=req.amount,date_of_expense=req.date_of_expense)
        session.add(expense)
        await session.commit()
        await session.refresh(expense)
        return expense
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")
    
    
@router.delete("/{expense_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(expense_id:UUID, user_id: UUID, session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = (await session.exec(user_stmt)).first()
    if user:
        exp_stmt = select(Expense).where(Expense.expense_id == expense_id, Expense.user_id == user_id)
        expense = (await session.exec(exp_stmt)).first()
        if expense:
            await session.delete(expense)
            await session.commit()
        else:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="expense not found")
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

@router.patch("/{expense_id}",status_code=status.HTTP_200_OK)
async def partial_expense_update(req: ExpenseUpdate, expense_id:UUID, user_id: UUID,session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = (await session.exec(user_stmt)).first()
    if user:
        exp_stmt = select(Expense).where(Expense.expense_id == expense_id, Expense.user_id == user_id)
        expense = (await session.exec(exp_stmt)).first()
        if expense:
            if req.category is not None:
                await check_category(user_id, category=req.category, session=session)
            expense.sqlmodel_update(req.model_dump(exclude_unset=True))
            session.add(expense)
            await session.commit()
            await session.refresh(expense)
            return expense
        else:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="expense not found")
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")