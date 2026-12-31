import os
import certifi
from dotenv import load_dotenv
from urllib.parse import quote_plus

load_dotenv()

class Config:
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_NAME = os.getenv('DB_NAME', 'exam_seating')

    SQLALCHEMY_DATABASE_URI = (
        os.getenv('DATABASE_URL')
        or f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASSWORD)}@{DB_HOST}:4000/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
        "connect_args": {"ssl": {"ca": certifi.where()}},
    }

    SECRET_KEY = os.getenv('SECRET_KEY')
    if not SECRET_KEY or SECRET_KEY == 'change-this-later':
        raise RuntimeError(
            "SECRET_KEY environment variable must be set to a strong random value."
        )

    ALLOWED_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            'ALLOWED_ORIGINS',
            'http://localhost:5173,http://127.0.0.1:5173,'
            'https://automaticseatingarrangement.netlify.app,'
            'https://automaticexamseating.netlify.app',
        ).split(',')
        if origin.strip()
    ]

    UPLOAD_FOLDER = 'uploads'
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max upload size