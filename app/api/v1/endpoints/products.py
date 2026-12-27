from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
router = APIRouter()
from ....services.auth_service import get_current_user
from ....services.product_service import ProductService
from ....core.database import get_db
import sqlite3, shutil, os, uuid
from pydantic import BaseModel

class ProductPhysical(BaseModel):
    category_id: int
    title: str
    description: str
    price: int
    stock: int = 1
    weight: float | None = None
    dimensions: str | None = None
    shipping_city: str | None = None
    photos: list[str] = []

class ProductDigital(BaseModel):
    category_id: int
    title: str
    description: str
    price: int
    file_path: str | None = None
    file_size: int | None = None
    cover_image: str | None = None

@router.get("/physical")
def list_physical(db: sqlite3.Connection = Depends(get_db), search: str | None = None, category: str | None = None, city: str | None = None, min_price: int | None = None, max_price: int | None = None, type: str | None = None):
    if category in (None, "", "null"):
        category = None
    return ProductService.get_physical_products(db, search, category, city, min_price, max_price)

@router.get("/digital")
def list_digital(db: sqlite3.Connection = Depends(get_db), search: str | None = None, category: str | None = None, min_price: int | None = None, max_price: int | None = None, type: str | None = None):
    if category in (None, "", "null"):
        category = None
    return ProductService.get_digital_products(db, search, category, min_price, max_price)

@router.get("/categories")
def list_categories(db: sqlite3.Connection = Depends(get_db), type: str | None = None):
    cursor = db.cursor()
    if type:
        cursor.execute("SELECT id, name FROM categories WHERE type = ? ORDER BY name", (type,))
    else:
        cursor.execute("SELECT id, name FROM categories ORDER BY name")
    return [dict(r) for r in cursor.fetchall()]

@router.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename)[1]
    filename = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join("static", "uploads", filename)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    return {"url": f"/static/uploads/{filename}"}

@router.post("/physical")
def create_physical(req: ProductPhysical, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    pid = ProductService.create_physical(db, current_user['id'], req.category_id, req.title, req.description, req.price, req.stock, req.weight, req.dimensions, req.shipping_city, req.photos)
    return {"id": pid, "message": "Produit physique publié"}

@router.post("/digital")
def create_digital(req: ProductDigital, current_user = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    pid = ProductService.create_digital(db, current_user['id'], req.category_id, req.title, req.description, req.price, req.file_path, req.file_size, req.cover_image)
    return {"id": pid, "message": "Produit numérique publié"}
