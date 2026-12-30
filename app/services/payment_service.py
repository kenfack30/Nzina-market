import requests
import hmac
import hashlib
import uuid
from app.core.config import settings


class PaymentService:
    @staticmethod
    def initiate_notchpay(amount, email, order_id, description, phone="697291331", name="Client Nzina"):
        reference = str(uuid.uuid4())
        payload = {
            "amount": int(amount),
            "currency": "XAF",
            "customer": {
                "name": name,
                "email": email,
                "phone": phone
            },
            "description": description,
            "reference": reference,
            "callback": getattr(settings, "CALLBACK_URL", "https://nzina-market.onrender.com/api/v1/payments/webhook")
        }
        headers = {
            "Authorization": settings.NOTCHPAY_PUBLIC_KEY,
            "Content-Type": "application/json"
        }
        try:
            r = requests.post("https://api.notchpay.co/payments", json=payload, headers=headers, timeout=30)
            data = r.json()
            auth_url = data.get("authorization_url")
            if not auth_url:
                return {"authorization_url": None, "reference": reference, "error": data, "status_code": r.status_code}
            return {"authorization_url": auth_url, "reference": reference, "raw": data}
        except Exception as e:
            return {"authorization_url": None, "reference": reference, "error": str(e)}

    @staticmethod
    def verify_webhook_signature(payload, signature):
        expected = hmac.new(
            settings.NOTCHPAY_HASH_KEY.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        return hmac.compare_digest(expected, signature or "")
