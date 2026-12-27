import uuid
from datetime import datetime, timedelta
import secrets

class OrderService:
    @staticmethod
    def create_order(db, buyer_id, seller_id, total_amount, payment_method, address, phone):
        order_number = f"NZ-{secrets.token_hex(4).upper()}"
        commission = int(total_amount * 0.10)
        seller_amount = total_amount - commission

        cursor = db.cursor()
        cursor.execute(
            """INSERT INTO orders (order_number, buyer_id, seller_id, total_amount, commission_amount, seller_amount, status, payment_method, delivery_address, phone)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (order_number, buyer_id, seller_id, total_amount, commission, seller_amount, 'en_attente_paiement', payment_method, address, phone)
        )
        db.commit()
        return order_number

    @staticmethod
    def get_order(db, order_number):
        cursor = db.cursor()
        cursor.execute("SELECT * FROM orders WHERE order_number = ?", (order_number,))
        res = cursor.fetchone()
        return dict(res) if res else None

    @staticmethod
    def update_status(db, order_number, status):
        cursor = db.cursor()
        cursor.execute("UPDATE orders SET status = ? WHERE order_number = ?", (status, order_number))
        db.commit()

    @staticmethod
    def generate_download_link(db, order_number):
        token = secrets.token_urlsafe(32)
        expires = (datetime.utcnow() + timedelta(days=7)).isoformat()
        cursor = db.cursor()
        cursor.execute(
            "UPDATE orders SET download_token = ?, download_expires_at = ?, download_limit = 3, download_count = 0 WHERE order_number = ?",
            (token, expires, order_number)
        )
        db.commit()
        return token
