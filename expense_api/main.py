from uuid import UUID

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from expense_api.core.models import ExpenseCreate, UserCreate
from expense_api.db.models import Expense, User
from expense_api.db.session import get_session
from expense_api.utils import hash_password

app = FastAPI(title="Expense API")

@app.get("/",tags=["Sanity Check"])
@app.get("/health",tags=["Sanity Check"])
def health_check():
    return {
        "status":"ok"
    }

@app.post("/expenses",status_code=status.HTTP_201_CREATED,tags=["Expenses"])
def create_expense(req: ExpenseCreate, user_id: UUID, session = Depends(get_session)):
    expense = Expense(user_id=user_id,category=req.category,amount=req.amount)
    session.add(expense)
    session.commit()
    session.refresh(expense)
    return expense

@app.get("/expenses",status_code=status.HTTP_200_OK, tags=["Expenses"])
def get_expenses(user_id: UUID, session = Depends(get_session)):
    if session.get(User, user_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="User not found")
    statement = select(Expense).where(Expense.user_id == user_id)
    return session.exec(statement).all()

@app.post("/users", status_code=status.HTTP_201_CREATED,tags=["Users"])
def create_user(req: UserCreate, session = Depends(get_session)):
    user = User(email=req.email, hashed_password=hash_password(req.password))
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    session.refresh(user)
    return user

if __name__ == "__main__":
    uvicorn.run("expense_api.main:app",host="127.0.0.1",port=8000,reload=True)