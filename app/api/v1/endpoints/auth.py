from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
router = APIRouter()
from ....services.auth_service import AuthService, get_current_user, oauth2_scheme
from ....core.database import get_db
from ....core.security import create_access_token
import sqlite3
from pydantic import BaseModel

class RegisterRequest(BaseModel):
    full_name: str
    email: str
    phone: str
    city: str
    password: str

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/register")
def register(req: RegisterRequest, db: sqlite3.Connection = Depends(get_db)):
    user_id = AuthService.register(db, req.full_name, req.email, req.phone, req.city, req.password)
    access_token = create_access_token(subject=str(user_id))
    return {"access_token": access_token, "token_type": "bearer", "user_id": user_id}

@router.post("/login")
def login(req: LoginRequest, db: sqlite3.Connection = Depends(get_db)):
    user = AuthService.authenticate(db, req.email, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(subject=str(user['id']))
    return {"access_token": access_token, "token_type": "bearer", "user": user}
