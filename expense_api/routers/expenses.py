from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlmodel import select

from expense_api.core.models import (
    ExpenseCreate,
    ExpenseUpdate,
)
from expense_api.db.models import Category, Expense
from expense_api.deps import CurrentUserDep, SessionDep

router = APIRouter(prefix="/api/v1/expenses")

async def check_category(user_id: UUID, category: str, session: SessionDep):
    cat_stmt = select(Category).where(Category.name == category, Category.user_id == user_id)
    if (await session.exec(cat_stmt)).first() is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Category not found")

@router.get("/",status_code=status.HTTP_200_OK)
async def get_expenses(current_user: CurrentUserDep, session: SessionDep, category: str | None = None,
limit: Annotated[int, Query(ge=1, le=100)]=20,
offset: Annotated[int,Query(ge=0)]=0):
    statement = select(Expense).where(Expense.user_id == current_user.id)
    if category:
        statement = statement.where(Expense.category == category)
    return (await session.exec(statement.offset(offset).limit(limit))).all()

@router.get("/{expense_id}",status_code=status.HTTP_200_OK)
async def get_expense(expense_id: UUID, current_user: CurrentUserDep, session: SessionDep):
    statement = select(Expense).where(
        Expense.expense_id == expense_id,
        Expense.user_id == current_user.id,
    )
    expense = (await session.exec(statement)).first()
    if expense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    return expense

@router.post("/",status_code=status.HTTP_201_CREATED)
async def create_expense(req: ExpenseCreate, current_user: CurrentUserDep, session: SessionDep):
    await check_category(current_user.id, category=req.category, session=session)
    expense = Expense(user_id=current_user.id,category=req.category,amount=req.amount,date_of_expense=req.date_of_expense)
    session.add(expense)
    await session.commit()
    await session.refresh(expense)
    return expense

@router.delete("/{expense_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(expense_id: UUID, current_user: CurrentUserDep, session: SessionDep):
    statement = select(Expense).where(
        Expense.expense_id == expense_id,
        Expense.user_id == current_user.id,
    )
    expense = (await session.exec(statement)).first()
    if expense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    await session.delete(expense)
    await session.commit()

@router.patch("/{expense_id}",status_code=status.HTTP_200_OK)
async def partial_expense_update(req: ExpenseUpdate, expense_id: UUID, current_user: CurrentUserDep, session: SessionDep):
    statement = select(Expense).where(
        Expense.expense_id == expense_id,
        Expense.user_id == current_user.id,
    )
    expense = (await session.exec(statement)).first()
    if expense is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    if req.category is not None:
        await check_category(current_user.id, category=req.category, session=session)
    expense.sqlmodel_update(req.model_dump(exclude_unset=True))
    session.add(expense)
    await session.commit()
    await session.refresh(expense)
    return expense
