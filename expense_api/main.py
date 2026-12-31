from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from expense_api.db.session import create_db_and_tables
from expense_api.routers import (
    admin,
    auth,
    categories,
    expenses,
    health,
    reports,
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await create_db_and_tables()
    yield

app = FastAPI(title="Expense API",lifespan=lifespan)

app.include_router(health.router,tags=["health"])
app.include_router(users.router,tags=["users"])
app.include_router(expenses.router,tags=["expenses"])
app.include_router(categories.router,tags=["categories"])
app.include_router(auth.router,tags=["auth"])
app.include_router(admin.router, tags=["admin"])
app.include_router(reports.router,tags=["reports"])

if __name__ == "__main__":
    uvicorn.run("expense_api.main:app",host="127.0.0.1",port=8000,reload=True)