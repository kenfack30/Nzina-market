from fastapi import APIRouter, Depends, HTTPException
router = APIRouter()
from ....services.auth_service import get_current_user
from ....services.ad_service import AdService
from ....core.database import get_db
import sqlite3
from pydantic import BaseModel

class AdCreate(BaseModel):
    title: str
    description: str
    target_city: str | None = None
    duration_days: int

@router.post("/campaigns")
def create_campaign(req: AdCreate, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if req.duration_days not in [1, 3, 7, 30]:
        raise HTTPException(status_code=400, detail="Durée invalide")
    campaign_id = AdService.create_campaign(db, current_user['id'], req.title, req.description, req.target_city, req.duration_days)
    return {"campaign_id": campaign_id, "message": "Campagne créée"}

@router.get("/campaigns")
def my_campaigns(current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM ad_campaigns WHERE advertiser_id = ? ORDER BY created_at DESC", (current_user['id'],))
    return [dict(r) for r in cursor.fetchall()]

@router.get("/active")
def active_ads(db: sqlite3.Connection = Depends(get_db), city: str | None = None):
    return AdService.get_active_ads(db, city)

@router.post("/campaigns/{campaign_id}/click")
def click_campaign(campaign_id: int, db: sqlite3.Connection = Depends(get_db)):
    AdService.track_click(db, campaign_id)
    return {"message": "Clic enregistré"}

@router.get("/stats")
def ads_stats(db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT SUM(impressions) as impressions, SUM(clicks) as clicks FROM ad_campaigns WHERE is_active = 1")
    row = cursor.fetchone()
    return {"impressions": row['impressions'] or 0, "clicks": row['clicks'] or 0}
