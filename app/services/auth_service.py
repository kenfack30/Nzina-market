import sqlite3
from jose import jwt, JWTError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from ..core.config import settings
from ..core.database import get_db
from ..core.security import get_password_hash, verify_password

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def get_current_user(token: str = Depends(oauth2_scheme), db: sqlite3.Connection = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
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
    return dict(user)

class AuthService:
    @staticmethod
    def register(db, full_name, email, phone, city, password):
        hashed_password = get_password_hash(password)
        try:
            cursor = db.cursor()
            cursor.execute(
                "INSERT INTO users (full_name, email, phone, city, password_hash) VALUES (?, ?, ?, ?, ?)",
                (full_name, email, phone, city, hashed_password)
            )
            db.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError as e:
            if "email" in str(e):
                raise HTTPException(status_code=400, detail="Email already registered")
            if "phone" in str(e):
                raise HTTPException(status_code=400, detail="Phone already registered")
            raise HTTPException(status_code=400, detail="Registration failed")

    @staticmethod
    def authenticate(db, email, password):
        cursor = db.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
        if not user or not verify_password(password, user['password_hash']):
            return None
        return dict(user)
