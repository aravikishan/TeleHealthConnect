"""Pytest fixtures for TeleHealthConnect tests."""

import os
import sys
import json
import pytest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Override config before importing anything else
os.environ["DATABASE_URL"] = "sqlite:///test_telehealthconnect.db"

import config
config.TESTING = True
config.SQLALCHEMY_DATABASE_URI = "sqlite:///test_telehealthconnect.db"

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from models.database import Base
from models.schemas import Patient, Doctor, Appointment, Consultation, Prescription, VitalRecord


@pytest.fixture(scope="function")
def db_session():
    """Create a fresh in-memory database session for each test."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture
def sample_patient(db_session):
    """Create and return a sample patient."""
    patient = Patient(
        id="pat001",
        first_name="Alice",
        last_name="Johnson",
        email="alice.johnson@example.com",
        phone="+1-555-0101",
        date_of_birth="1990-05-15",
        gender="Female",
        blood_type="A+",
        allergies="Penicillin",
        is_active=True,
    )
    db_session.add(patient)
    db_session.commit()
    return patient


@pytest.fixture
def sample_doctor(db_session):
    """Create and return a sample doctor."""
    doctor = Doctor(
        id="doc001",
        first_name="Robert",
        last_name="Smith",
        email="dr.smith@example.com",
        phone="+1-555-0201",
        specialization="Internal Medicine",
        license_number="MD-12345",
        years_of_experience=15,
        bio="Board-certified internist with 15 years of experience.",
        consultation_fee=150.0,
        rating=4.8,
        is_available=True,
    )
    db_session.add(doctor)
    db_session.commit()
    return doctor


@pytest.fixture
def sample_appointment(db_session, sample_patient, sample_doctor):
    """Create and return a sample appointment."""
    appointment = Appointment(
        id="appt001",
        patient_id=sample_patient.id,
        doctor_id=sample_doctor.id,
        scheduled_date="2025-06-15",
        scheduled_time="10:00",
        duration_minutes=30,
        appointment_type="general",
        reason="Annual checkup",
        status="scheduled",
        is_video=True,
    )
    db_session.add(appointment)
    db_session.commit()
    return appointment


@pytest.fixture
def sample_consultation(db_session, sample_patient, sample_doctor, sample_appointment):
    """Create and return a sample consultation."""
    from datetime import datetime, timezone

    consultation = Consultation(
        id="cons001",
        appointment_id=sample_appointment.id,
        patient_id=sample_patient.id,
        doctor_id=sample_doctor.id,
        status="in_progress",
        started_at=datetime.now(timezone.utc),
        chief_complaint="Persistent headache for 3 days",
        is_video=True,
    )
    db_session.add(consultation)
    db_session.commit()
    return consultation


@pytest.fixture
def sample_vitals(db_session, sample_patient):
    """Create and return sample vital records."""
    vital = VitalRecord(
        id="vit001",
        patient_id=sample_patient.id,
        systolic_bp=120.0,
        diastolic_bp=80.0,
        heart_rate=72.0,
        temperature=36.6,
        spo2=98.0,
        weight=70.0,
        respiratory_rate=16.0,
    )
    db_session.add(vital)
    db_session.commit()
    return vital
