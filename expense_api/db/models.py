from datetime import date
from uuid import UUID, uuid4

from pydantic import EmailStr
from sqlmodel import Field, SQLModel, UniqueConstraint


class User(SQLModel, table=True):
    id: UUID = Field(default_factory=uuid4,primary_key=True)
    email: EmailStr = Field(unique=True, index=True)
    hashed_password: str
    role: str = Field(default="user")

class Expense(SQLModel, table=True):
    expense_id: UUID = Field(default_factory= uuid4,primary_key=True)
    user_id: UUID = Field(foreign_key="user.id",index=True)
    category: str = Field(description="category of the expense",index=True)
    amount: float = Field(description="expense amount")
    date_of_expense: date

class Category(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("user_id", "name"),)
    
    id: UUID = Field(default_factory=uuid4,primary_key=True)
    user_id: UUID = Field(foreign_key="user.id",index=True)
    name: str
