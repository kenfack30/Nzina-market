import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

load_dotenv()

class Settings(BaseSettings):
    NOTCHPAY_PUBLIC_KEY: str = os.getenv("NOTCHPAY_PUBLIC_KEY", "")
    NOTCHPAY_SECRET_KEY: str = os.getenv("NOTCHPAY_SECRET_KEY", "")
    NOTCHPAY_HASH_KEY: str = os.getenv("NOTCHPAY_HASH_KEY", "")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "nzina_secret")
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 43200))
    DATABASE_URL: str = os.getenv("DATABASE_URL", "database.sqlite")

settings = Settings()

from app.core.database import init_db
from app.api.v1.api import router as api_router

init_db()

app = FastAPI(title="Nzina Market")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
static_dir = os.path.abspath(os.path.join(BASE_DIR, "..", "static"))
uploads_dir = os.path.join(static_dir, "uploads")
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

app.include_router(api_router, prefix="/api/v1")

@app.get("/")
def root():
    return FileResponse(os.path.join(static_dir, "index.html"))

@app.get("/admin")
def admin_page():
    return FileResponse(os.path.join(static_dir, "admin.html"))
