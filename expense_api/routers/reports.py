from datetime import date

from fastapi import APIRouter
from sqlmodel import func, select

from expense_api.core.models import MonthlyReport
from expense_api.db.models import Expense
from expense_api.deps import CurrentUserDep, SessionDep

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.get("/", response_model=MonthlyReport)
async def generate_expense_report(current_user: CurrentUserDep, session: SessionDep):
    statement = (
        select(Expense.category, func.sum(Expense.amount), func.count())
        .where(
            Expense.user_id == current_user.id,
            Expense.date_of_expense >= date.today().replace(day=1),
        )
        .group_by(Expense.category)
    )
    rows = (await session.exec(statement)).all()
    return {
        "month": date.today().strftime("%Y-%m"),
        "grand_total": round(sum(total for _, total, _ in rows), 2),
        "by_category": [
            {"category": category, "total": round(total, 2), "count": count}
            for category, total, count in rows
        ],
    }
