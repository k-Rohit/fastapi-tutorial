from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import select

from expense_api.core.models import CategoryCreate
from expense_api.db.models import Category
from expense_api.deps import CurrentUserDep, SessionDep

router = APIRouter(prefix="/api/v1/categories")

@router.post("/",status_code=status.HTTP_201_CREATED)
async def create_category(req: CategoryCreate, current_user: CurrentUserDep, session: SessionDep):
    category = Category(user_id=current_user.id,name=req.category_name)
    try:
        session.add(category)
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This Category already exists!")
    await session.refresh(category)
    return category

@router.get("/",status_code=status.HTTP_200_OK)
async def get_categories(current_user: CurrentUserDep, session: SessionDep):
    stmt = select(Category).where(Category.user_id == current_user.id)
    return (await session.exec(stmt)).all()
