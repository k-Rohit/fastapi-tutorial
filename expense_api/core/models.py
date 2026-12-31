from datetime import date
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    user_id: UUID
    email: EmailStr

class ExpenseCreate(BaseModel):
    amount: float = Field(gt=0)
    category: str
    date_of_expense: date = Field(default_factory=date.today)
    

class ExpenseUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    category: str | None = None
    
class CategoryCreate(BaseModel):
    category_name : str = Field(description="Category of expense",min_length=1)

class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: str | None = None


class CategoryReport(BaseModel):
    category: str
    total: float
    count: int


class MonthlyReport(BaseModel):
    month: str
    currency: str
    grand_total: float
    by_category: list[CategoryReport]
