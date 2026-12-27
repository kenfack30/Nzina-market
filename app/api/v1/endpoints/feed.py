from fastapi import APIRouter, Depends
router = APIRouter()
from ....services.ad_service import AdService
from ....core.database import get_db
import sqlite3

@router.get("")
def feed(db: sqlite3.Connection = Depends(get_db), city: str | None = None):
    ads = AdService.get_active_ads(db, city)
    external_ad_slots = []
    if not ads:
        external_ad_slots = [{"slot": "admob_1", "type": "banner"}]
    return {"ads": ads, "external_ad_slots": external_ad_slots}
