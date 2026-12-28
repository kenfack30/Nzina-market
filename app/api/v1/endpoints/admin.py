from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from ....core.config import settings
from ....core.database import get_db
import sqlite3

router = APIRouter(prefix="/admin", tags=["admin"])
oauth2_scheme_admin = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_current_admin(token: str = Depends(oauth2_scheme_admin), db: sqlite3.Connection = Depends(get_db)):
    """Vérifie que l'utilisateur connecté a le rôle 'admin'."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Identifiants invalides",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    if user is None:
        raise credentials_exception
    if user['role'] != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès admin requis")
    return dict(user)


@router.get("/dashboard")
def dashboard(db: sqlite3.Connection = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) as count FROM users")
    total_users = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM users WHERE created_at >= date('now', '-7 days')")
    new_users_week = cursor.fetchone()['count']

    cursor.execute("SELECT COUNT(*) as count FROM users WHERE created_at >= date('now', '-30 days')")
    new_users_month = cursor.fetchone()['count']

    cursor.execute("SELECT SUM(commission_amount) as total FROM orders WHERE payment_status = 'completed'")
    total_commissions = cursor.fetchone()['total'] or 0

    cursor.execute("SELECT COUNT(*) as count FROM users WHERE is_verified_seller = 1")
    verified_sellers_count = cursor.fetchone()['count']

    subscription_revenue = verified_sellers_count * 5000

    cursor.execute("SELECT SUM(price_paid) as total FROM ad_campaigns WHERE is_active = 1")
    ads_revenue = cursor.fetchone()['total'] or 0

    cursor.execute("SELECT status, COUNT(*) as count FROM orders GROUP BY status")
    orders_by_status = {row['status']: row['count'] for row in cursor.fetchall()}

    cursor.execute("""
        SELECT date(created_at) as day, SUM(commission_amount) as amount
        FROM orders WHERE payment_status = 'completed' AND created_at >= date('now', '-7 days')
        GROUP BY date(created_at) ORDER BY day
    """)
    last_7_days = [{"date": row['day'], "amount": row['amount']} for row in cursor.fetchall()]

    return {
        "total_users": total_users,
        "new_users_week": new_users_week,
        "new_users_month": new_users_month,
        "total_commissions": total_commissions,
        "verified_sellers_count": verified_sellers_count,
        "subscription_revenue": subscription_revenue,
        "ads_revenue": ads_revenue,
        "orders_by_status": orders_by_status,
        "last_7_days_commissions": last_7_days
    }


@router.get("/users")
def list_users(db: sqlite3.Connection = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cursor = db.cursor()
    cursor.execute("SELECT id, full_name, email, phone, city, role, is_verified_seller, balance, average_rating, total_sales, created_at FROM users ORDER BY created_at DESC")
    return [dict(row) for row in cursor.fetchall()]


@router.get("/orders")
def list_orders(db: sqlite3.Connection = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cursor = db.cursor()
    cursor.execute("""
        SELECT o.order_number, o.total_amount, o.commission_amount, o.seller_amount, o.status, o.payment_status, o.created_at,
               u_buyer.full_name as buyer_name, u_seller.full_name as seller_name
        FROM orders o
        LEFT JOIN users u_buyer ON o.buyer_id = u_buyer.id
        LEFT JOIN users u_seller ON o.seller_id = u_seller.id
        ORDER BY o.created_at DESC
    """)
    return [dict(row) for row in cursor.fetchall()]


@router.get("/campaigns")
def list_campaigns(db: sqlite3.Connection = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cursor = db.cursor()
    cursor.execute("SELECT id, advertiser_id, title, description, target_city, price_paid, duration_days, start_date, end_date, is_active, impressions, clicks FROM ad_campaigns ORDER BY created_at DESC")
    return [dict(row) for row in cursor.fetchall()]


@router.get("/revenue")
def revenue(db: sqlite3.Connection = Depends(get_db), admin: dict = Depends(get_current_admin)):
    cursor = db.cursor()

    cursor.execute("SELECT SUM(commission_amount) as total FROM orders WHERE payment_status = 'completed'")
    commissions_total = cursor.fetchone()['total'] or 0

    cursor.execute("SELECT COUNT(*) as count FROM users WHERE is_verified_seller = 1")
    subs_count = cursor.fetchone()['count']
    subscriptions_total = subs_count * 5000

    cursor.execute("SELECT SUM(price_paid) as total FROM ad_campaigns WHERE is_active = 1")
    ads_total = cursor.fetchone()['total'] or 0

    grand_total = commissions_total + subscriptions_total + ads_total

    cursor.execute("""
        SELECT date(o.created_at) as day,
               SUM(o.commission_amount) as commissions,
               COUNT(DISTINCT CASE WHEN u.is_verified_seller = 1 THEN u.id END) as new_subscribers
        FROM orders o JOIN users u ON u.id = o.seller_id
        WHERE o.payment_status = 'completed' AND o.created_at >= date('now', '-7 days')
        GROUP BY date(o.created_at) ORDER BY day
    """)
    detail_7j = [{"day": row['day'], "commissions": row['commissions'] or 0, "subscribers": row['new_subscribers'] or 0} for row in cursor.fetchall()]

    return {
        "commissions_total": commissions_total,
        "subscriptions_total": subscriptions_total,
        "ads_total": ads_total,
        "grand_total": grand_total,
        "detail_par_jour": detail_7j
    }
