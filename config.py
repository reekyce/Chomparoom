
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import URL

# Project root directory
BASE_DIR = Path(__file__).resolve().parent

# Load .env from the project root
load_dotenv(BASE_DIR / ".env", override=True)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-key")

    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", 3306)),
        database=os.getenv("DB_NAME", "room_rental"),
        query={"charset": "utf8mb4"}
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
