from fastapi import APIRouter

from .endpoints import auth, users, products, orders, payments, reviews, ads, feed, admin

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(users.router, prefix="/users", tags=["users"])
router.include_router(products.router, prefix="/products", tags=["products"])
router.include_router(orders.router, prefix="/orders", tags=["orders"])
router.include_router(payments.router, prefix="/payments", tags=["payments"])
router.include_router(reviews.router, prefix="/reviews", tags=["reviews"])
router.include_router(ads.router, prefix="/ads", tags=["ads"])
router.include_router(feed.router, prefix="/feed", tags=["feed"])
router.include_router(admin.router, prefix="/admin", tags=["admin"])
