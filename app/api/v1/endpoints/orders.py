from fastapi import APIRouter, Depends, HTTPException
router = APIRouter()
from ....services.auth_service import get_current_user
from ....services.order_service import OrderService
from ....core.database import get_db
import sqlite3
from pydantic import BaseModel

class OrderCreate(BaseModel):
    seller_id: int
    total_amount: int
    payment_method: str
    address: str | None = None
    phone: str | None = None

@router.post("")
def create_order(req: OrderCreate, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    order_number = OrderService.create_order(db, current_user['id'], req.seller_id, req.total_amount, req.payment_method, req.address, req.phone)
    return {"order_number": order_number, "message": "Commande créée"}

@router.get("/track/{order_number}/{token}")
def track(order_number: str, token: str | None = None, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT order_number, status, created_at FROM orders WHERE order_number = ?", (order_number,))
    order = cursor.fetchone()
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    return dict(order)

@router.get("/{order_id}")
def get_order(order_id: str, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    order = OrderService.get_order(db, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    return order

@router.post("/{order_number}/report-problem")
def report_problem(order_number: str, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    cursor.execute("SELECT buyer_id FROM orders WHERE order_number = ?", (order_number,))
    order = cursor.fetchone()
    if not order:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    if order['buyer_id'] != current_user['id']:
        raise HTTPException(status_code=403, detail="Non autorisé")
    OrderService.update_status(db, order_number, 'litige')
    return {"message": "Problème signalé, commande passée en litige"}
