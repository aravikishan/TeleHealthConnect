"""Database engine, session, and base model setup for TeleHealthConnect."""

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

import config

# Ensure the instance directory exists
instance_dir = os.path.join(config.BASE_DIR, "instance")
os.makedirs(instance_dir, exist_ok=True)

engine = create_engine(
    config.SQLALCHEMY_DATABASE_URI,
    connect_args={"check_same_thread": False},
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def create_tables() -> None:
    """Create all tables defined in ORM models."""
    from models import schemas  # noqa: F401 -- ensure models are imported
    Base.metadata.create_all(bind=engine)


def get_db():
    """Yield a database session, ensuring proper cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
