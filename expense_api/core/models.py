from pydantic import BaseModel, Field, UUID4, EmailStr, SecretStr
from typing import Literal
from datetime import date, datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    pass 

class ExpenseCreate(BaseModel):
    amount: float = Field(gt=0)
    category: Literal["food","travel","electricity"]
    date_of_expense: date = Field(default_factory=date.today)
    

class ExpenseResponse(BaseModel):
    pass