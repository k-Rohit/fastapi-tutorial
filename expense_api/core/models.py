from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, SecretStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    user_id: UUID
    email: EmailStr

class ExpenseCreate(BaseModel):
    amount: float = Field(gt=0)
    category: Literal["food","travel","electricity"]
    date_of_expense: date = Field(default_factory=date.today)
    

class ExpenseUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    category: Literal["food", "travel", "electricity"] | None = None