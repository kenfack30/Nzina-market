import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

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
