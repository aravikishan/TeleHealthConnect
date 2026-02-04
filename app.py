"""TeleHealthConnect -- FastAPI application entry point.

A telemedicine platform for virtual healthcare delivery with
patient management, appointment scheduling, video consultations,
prescription management, and vital signs tracking.

Architecture: React SPA frontend served via FastAPI with REST API backend.
"""

import json
import logging
import os
import sys

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import config
from models.database import create_tables, SessionLocal

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def seed_database() -> int:
    """Load seed data into the database if it is empty."""
    from models.schemas import Patient, Doctor, Appointment

    db = SessionLocal()
    try:
        if db.query(Patient).first() is not None:
            return 0

        seed_path = os.path.join(os.path.dirname(__file__), "seed_data", "data.json")
        if not os.path.exists(seed_path):
            return 0

        with open(seed_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        count = 0

        for doc_data in data.get("doctors", []):
            doctor = Doctor(
                id=doc_data.get("id"),
                first_name=doc_data["first_name"],
                last_name=doc_data["last_name"],
                email=doc_data["email"],
                phone=doc_data.get("phone", ""),
                specialization=doc_data["specialization"],
                license_number=doc_data.get("license_number", ""),
                years_of_experience=doc_data.get("years_of_experience", 0),
                bio=doc_data.get("bio", ""),
                consultation_fee=doc_data.get("consultation_fee", 0),
                rating=doc_data.get("rating", 0),
                is_available=True,
            )
            db.add(doctor)
            count += 1

        for pat_data in data.get("patients", []):
            patient = Patient(
                id=pat_data.get("id"),
                first_name=pat_data["first_name"],
                last_name=pat_data["last_name"],
                email=pat_data["email"],
                phone=pat_data.get("phone", ""),
                date_of_birth=pat_data.get("date_of_birth", ""),
                gender=pat_data.get("gender", ""),
                blood_type=pat_data.get("blood_type", ""),
                allergies=pat_data.get("allergies", ""),
                medical_history=pat_data.get("medical_history", ""),
            )
            db.add(patient)
            count += 1

        db.commit()

        # Seed appointments after patients and doctors exist
        for appt_data in data.get("appointments", []):
            appointment = Appointment(
                id=appt_data.get("id"),
                patient_id=appt_data["patient_id"],
                doctor_id=appt_data["doctor_id"],
                scheduled_date=appt_data["scheduled_date"],
                scheduled_time=appt_data["scheduled_time"],
                duration_minutes=appt_data.get("duration_minutes", 30),
                appointment_type=appt_data.get("appointment_type", "general"),
                reason=appt_data.get("reason", ""),
                status=appt_data.get("status", "scheduled"),
                is_video=appt_data.get("is_video", True),
            )
            db.add(appointment)
            count += 1

        db.commit()
        return count
    except Exception as exc:
        db.rollback()
        logger.warning("Could not seed database: %s", exc)
        return 0
    finally:
        db.close()


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Startup and shutdown lifecycle events."""
    create_tables()
    seeded = seed_database()
    if seeded:
        logger.info("Seeded database with %d records", seeded)
    logger.info(
        "TeleHealthConnect started on port %d", config.PORT
    )
    yield
    logger.info("TeleHealthConnect shutting down")


def create_app() -> FastAPI:
    """Application factory -- create and configure the FastAPI instance."""
    application = FastAPI(
        title="TeleHealthConnect",
        description="Telemedicine Platform for Virtual Healthcare Delivery",
        version="1.0.0",
        lifespan=lifespan,
    )

    # Mount frontend static files
    base_dir = os.path.dirname(os.path.abspath(__file__))
    frontend_dir = os.path.join(base_dir, "frontend")
    static_dir = os.path.join(frontend_dir, "static")
    os.makedirs(static_dir, exist_ok=True)

    application.mount(
        "/static", StaticFiles(directory=static_dir), name="static"
    )

    # Include routers
    from routes.api import router as api_router
    from routes.views import router as views_router

    application.include_router(api_router)
    application.include_router(views_router)

    return application


app = create_app()
