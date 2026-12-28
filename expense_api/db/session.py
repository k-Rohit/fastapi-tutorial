from sqlmodel import Session, SQLModel, create_engine

from expense_api.core.config import get_settings
from expense_api.db.models import Expense, User  # noqa: F401

engine = create_engine(get_settings().database_url)

def get_session():
    with Session(engine) as session:
        yield session

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
    

