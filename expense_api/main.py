from typing import Annotated
from uuid import UUID

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from expense_api.core.models import ExpenseCreate, ExpenseUpdate, UserCreate, UserResponse
from expense_api.db.models import Expense, User
from expense_api.db.session import get_session
from expense_api.utils import hash_password

SessionDep = Annotated[Session, Depends(get_session)]


app = FastAPI(title="Expense API")

@app.get("/",tags=["Sanity Check"])
@app.get("/health",tags=["Sanity Check"])
def health_check():
    return {
        "status":"ok"
    }

@app.get("/expenses",status_code=status.HTTP_200_OK, tags=["Expenses"])
def get_expenses(user_id: UUID ,session : SessionDep, category: str | None = None,
                limit: Annotated[int, Query(ge=1, le=100)]=20,
                offset: Annotated[int,Query(ge=0)]=0):
    if session.get(User, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="User not found")
    statement = select(Expense).where(Expense.user_id == user_id)
    if category:
        statement = statement.where(Expense.category == category)   
    return session.exec(statement.offset(offset).limit(limit)).all()

@app.get("/expenses/{expense_id}",status_code=status.HTTP_200_OK,tags=["Expenses"])
def get_expense(expense_id:UUID, user_id: UUID, session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = session.exec(user_stmt).first()
    if user:
        exp_stmt = select(Expense).where(Expense.expense_id == expense_id, Expense.user_id == user_id)
        expense = session.exec(exp_stmt).first()
        if expense:
            return expense
        else:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="expense not found")
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

@app.post("/expenses",status_code=status.HTTP_201_CREATED,tags=["Expenses"])
def create_expense(req: ExpenseCreate, user_id: UUID, session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = session.exec(user_stmt).first()
    if user:
        expense = Expense(user_id=user_id,category=req.category,amount=req.amount,date_of_expense=req.date_of_expense)
        session.add(expense)
        session.commit()
        session.refresh(expense)
        return expense
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

@app.post("/users", status_code=status.HTTP_201_CREATED,tags=["Users"],response_model=UserResponse)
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

@app.delete("/expenses/{expense_id}",status_code=status.HTTP_204_NO_CONTENT,tags=["Expenses"])
def delete_expense(expense_id:UUID, user_id: UUID, session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = session.exec(user_stmt).first()
    if user:
        exp_stmt = select(Expense).where(Expense.expense_id == expense_id, Expense.user_id == user_id)
        expense = session.exec(exp_stmt).first()
        if expense:
            session.delete(expense)
            session.commit()
        else:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="expense not found")
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

@app.patch("/expenses/{expense_id}",status_code=status.HTTP_200_OK,tags=["Expenses"])
def partial_expense_update(req: ExpenseUpdate, expense_id:UUID, user_id: UUID,session: SessionDep):
    user_stmt = select(User).where(User.id == user_id)
    user = session.exec(user_stmt).first()
    if user:
        exp_stmt = select(Expense).where(Expense.expense_id == expense_id, Expense.user_id == user_id)
        expense = session.exec(exp_stmt).first()
        if expense:
            expense.sqlmodel_update(req.model_dump(exclude_unset=True))
            session.add(expense)
            session.commit()
            session.refresh(expense)
            return expense
        else:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="expense not found")
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="user not found")

if __name__ == "__main__":
    uvicorn.run("expense_api.main:app",host="127.0.0.1",port=8000,reload=True)