from fastapi import APIRouter

router = APIRouter(tags=["health"])

@router.get("/")
@router.get("/health")
def health_check():
    return {"status": "ok"}