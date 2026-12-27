from fastapi import APIRouter, Depends, Request, HTTPException
router = APIRouter()
from ....services.auth_service import get_current_user
from ....services.payment_service import PaymentService
from ....services.order_service import OrderService
from ....core.database import get_db
import sqlite3
from pydantic import BaseModel

class PaymentInit(BaseModel):
    order_id: str
    amount: int
    email: str
    description: str = "Payment"

@router.post("/initiate")
def initiate(req: PaymentInit, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    result = PaymentService.initiate_notchpay(req.amount, req.email, req.order_id, req.description)
    return {"payment_url": result["authorization_url"], "reference": result.get("reference")}

@router.post("/webhook")
async def webhook(request: Request, db: sqlite3.Connection = Depends(get_db)):
    body = await request.body()
    signature = request.headers.get("X-Signature")
    if not PaymentService.verify_webhook_signature(body.decode(), signature or ""):
        raise HTTPException(status_code=400, detail="Invalid signature")
    import json
    data = json.loads(body)
    order_id = data.get("order_id")
    reference = data.get("reference")
    PaymentService.handle_success(db, order_id, reference)
    return {"status": "ok"}

@router.post("/simulate")
def simulate(order_id: str, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    # Simuler un paiement réussi : statut payé, rétention 7 jours avant retrait
    cursor = db.cursor()
    cursor.execute("UPDATE orders SET status = 'payé', payment_status = 'completed' WHERE order_number = ?", (order_id,))
    cursor.execute("SELECT seller_id, seller_amount FROM orders WHERE order_number = ?", (order_id,))
    order = cursor.fetchone()
    if order:
        # Crédit du solde en attente (retrait possible après 7 jours)
        cursor.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (order['seller_amount'], order['seller_id']))
    db.commit()
    # Si produit numérique, générer le lien de téléchargement
    cursor.execute("SELECT download_token FROM orders WHERE order_number = ?", (order_id,))
    order_row = cursor.fetchone()
    if order_row and order_row['download_token'] is None:
        OrderService.generate_download_link(db, order_id)
    return {"message": "Paiement simulé avec succès", "order_id": order_id}
