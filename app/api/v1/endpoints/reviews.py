from fastapi import APIRouter, Depends, HTTPException
router = APIRouter()
from ....services.auth_service import get_current_user
from ....services.review_service import ReviewService
from ....core.database import get_db
import sqlite3
from pydantic import BaseModel

class ReviewCreate(BaseModel):
    order_id: str
    reviewee_id: int
    rating: int
    comment: str | None = None

@router.post("")
def add_review(req: ReviewCreate, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if not (1 <= req.rating <= 5):
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    ReviewService.add_review(db, req.order_id, current_user['id'], req.reviewee_id, req.rating, req.comment)
    return {"message": "Review added"}
