from uuid import UUID

import uvicorn
from fastapi import Depends, FastAPI, status

from expense_api.core.models import ExpenseCreate, UserCreate
from expense_api.db.models import Expense, User
from expense_api.db.session import get_session
from expense_api.utils import hash_password

app = FastAPI(title="Expense API")

@app.get("/")
@app.get("/health")
def health_check():
    return {
        "status":"ok"
    }


@app.post("/expenses",status_code=status.HTTP_201_CREATED)
def create_expense(req: ExpenseCreate, user_id: UUID, session = Depends(get_session)):
    expense = Expense(user_id=user_id,category=req.category,amount=req.amount)
    session.add(expense)
    session.commit()
    session.refresh(expense)
    return expense

@app.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(req: UserCreate, session = Depends(get_session)):
    user = User(email=req.email, hashed_password=hash_password(req.password))
    session.add(user)
    session.commit()
    session.refresh(user)
    return user
    
    

if __name__ == "__main__":
    uvicorn.run("expense_api.main:app",host="127.0.0.1",port=8000,reload=True)