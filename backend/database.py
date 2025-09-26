from sqlmodel import SQLModel, create_engine, Session
from sqlalchemy.orm import sessionmaker
from pathlib import Path
import os
from typing import Optional
from app.config import settings


# Base directory
BASE_DIR = Path(__file__).parent

# PostgreSQL database configuration
SQLALCHEMY_DATABASE_URL = f"{settings.database_url}"

# Create engine with PostgreSQL
engine = create_engine(SQLALCHEMY_DATABASE_URL)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Dependency for getting async DB session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Create database tables
def create_db_and_tables():
    SQLModel.metadata.create_all(engine)
