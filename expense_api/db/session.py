from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

from expense_api.db.models import Expense, User  # noqa: F401

sqlite_file_name = "expenses.db"
sqlite_file_path = Path(__file__).resolve().parent.parent / sqlite_file_name
sqlite_url = f"sqlite:///{sqlite_file_path}"

engine = create_engine(sqlite_url)

def get_session():
    with Session(engine) as session:
        yield session

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
    
create_db_and_tables()
    

