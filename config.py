"""Configuration loader. Uses environment variables and .env for local development."""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-prod")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URI", "mysql+mysqlconnector://root:password@localhost:3306/bulk_email_db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
    SES_SOURCE_EMAIL = os.getenv("SES_SOURCE_EMAIL")

    TRACKING_BASE_URL = os.getenv("TRACKING_BASE_URL", "http://localhost:5000/track")
    FOLLOWUP_DELAY_DAYS = int(os.getenv("FOLLOWUP_DELAY_DAYS", "3"))
    MAX_FOLLOWUPS = int(os.getenv("MAX_FOLLOWUPS", "1"))
