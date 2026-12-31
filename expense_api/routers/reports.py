from datetime import date

from fastapi import APIRouter
from sqlmodel import func, select

from expense_api.core.models import CategoryReport, MonthlyReport
from expense_api.db.models import Expense
from expense_api.deps import CurrentUserDep, SessionDep
from expense_api.services.exchange import convert_currency

router = APIRouter(prefix="/api/v1/reports", tags=["reports"])


@router.get("/", response_model=MonthlyReport)
async def generate_expense_report(
    current_user: CurrentUserDep,
    session: SessionDep,
    currency: str = "INR",
):
    rate = await convert_currency(currency)
    statement = (
        select(Expense.category, func.sum(Expense.amount), func.count())
        .where(
            Expense.user_id == current_user.id,
            Expense.date_of_expense >= date.today().replace(day=1),
        )
        .group_by(Expense.category)
    )
    rows = (await session.exec(statement)).all()
    return MonthlyReport(
        month=date.today().strftime("%Y-%m"),
        currency=currency.upper(),
        grand_total=round(sum(total for _, total, _ in rows) * rate, 2),
        by_category=[
            CategoryReport(
                category=category, total=round(total * rate, 2), count=count
            )
            for category, total, count in rows
        ],
    )
