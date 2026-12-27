from fastapi import APIRouter, Depends, HTTPException
router = APIRouter()
from ....services.auth_service import get_current_user
from ....services.payment_service import PaymentService
from ....core.database import get_db
import sqlite3
from pydantic import BaseModel

class SubscribeRequest(BaseModel):
    duration_months: int = 1

@router.post("/subscribe")
def subscribe(req: SubscribeRequest, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    # Abonnement Vendeur Vérifié : 5 000 FCFA/mois
    amount = 5000 * req.duration_months
    cursor = db.cursor()
    cursor.execute("UPDATE users SET is_verified_seller = 1 WHERE id = ?", (current_user['id'],))
    from datetime import datetime, timedelta
    now = datetime.utcnow()
    expires = (now + timedelta(days=30 * req.duration_months)).isoformat()
    cursor.execute("UPDATE users SET subscription_expires_at = ? WHERE id = ?", (expires, current_user['id']))
    # Enregistrement du paiement d'abonnement
    cursor.execute(
        "INSERT INTO payments (id, order_id, amount, method, status, notchpay_reference) VALUES (?, ?, ?, ?, ?, ?)",
        (str(__import__('uuid').uuid4()), f"SUB-{current_user['id']}", amount, 'notchpay', 'completed', f"sub-{current_user['id']}")
    )
    db.commit()
    return {"message": "Abonnement Vendeur Vérifié activé", "user_id": current_user['id'], "amount": amount}

@router.get("/profile")
def profile(current_user = Depends(get_current_user)):
    return current_user

@router.get("/me")
def me(current_user = Depends(get_current_user)):
    return current_user

@router.get("/orders")
def my_orders(current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM orders WHERE buyer_id = ? OR seller_id = ? ORDER BY created_at DESC", (current_user['id'], current_user['id']))
    return [dict(r) for r in cursor.fetchall()]
