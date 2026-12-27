import sqlite3
import hmac
import hashlib
import json
import uuid
from datetime import datetime, timedelta
from ..core.config import settings

class PaymentService:
    @staticmethod
    def initiate_notchpay(amount, email, order_id, description):
        # Simulation of Notch Pay API call
        payment_reference = str(uuid.uuid4())
        return {
            "status": "Accepted",
            "message": "Payment initialized",
            "authorization_url": f"https://api.notchpay.co/checkout/{payment_reference}",
            "reference": payment_reference
        }

    @staticmethod
    def verify_webhook_signature(payload: str, signature: str):
        if not signature:
            return False
        expected = hmac.new(
            settings.NOTCHPAY_HASH_KEY.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature)

    @staticmethod
    def handle_success(db, order_id, reference):
        cursor = db.cursor()
        # Update order status
        cursor.execute("UPDATE orders SET status = 'payé', payment_status = 'completed' WHERE order_number = ?", (order_id,))
        # Record payment
        cursor.execute(
            "INSERT INTO payments (id, order_id, amount, method, status, notchpay_reference) VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), order_id, 0, 'notchpay', 'completed', reference)
        )

        # Credit seller balance
        cursor.execute("SELECT seller_id, seller_amount FROM orders WHERE order_number = ?", (order_id,))
        order = cursor.fetchone()
        if order:
            cursor.execute("UPDATE users SET balance = balance + ? WHERE id = ?", (order['seller_amount'], order['seller_id']))

        # For digital products, generate download link (7 days, 3 attempts)
        OrderService.generate_download_link(db, order_id)

        db.commit()
