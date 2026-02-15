"""API route tests for TeleHealthConnect."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.schemas import Patient, Doctor, Appointment, Consultation


class TestPatientAPI:
    """Tests for the patient endpoints."""

    def test_patient_creation(self, db_session):
        """Test creating a new patient record."""
        patient = Patient(
            id="api_pat1",
            first_name="Test",
            last_name="User",
            email="test.user@api.com",
            phone="+1-555-9999",
        )
        db_session.add(patient)
        db_session.commit()

        result = db_session.query(Patient).filter(Patient.id == "api_pat1").first()
        assert result is not None
        assert result.first_name == "Test"
        assert result.email == "test.user@api.com"

    def test_patient_serialization(self, sample_patient):
        """Test patient to_dict serialization."""
        data = sample_patient.to_dict()
        assert data["id"] == "pat001"
        assert data["full_name"] == "Alice Johnson"
        assert data["email"] == "alice.johnson@example.com"
        assert data["blood_type"] == "A+"
        assert data["is_active"] is True

    def test_patient_unique_email(self, db_session, sample_patient):
        """Test that duplicate emails are rejected."""
        dup = Patient(
            id="pat002",
            first_name="Bob",
            last_name="Duplicate",
            email="alice.johnson@example.com",
        )
        db_session.add(dup)
        with pytest.raises(Exception):
            db_session.commit()
        db_session.rollback()


class TestDoctorAPI:
    """Tests for the doctor endpoints."""

    def test_doctor_creation(self, db_session):
        """Test creating a new doctor record."""
        doctor = Doctor(
            id="api_doc1",
            first_name="Jane",
            last_name="Doe",
            email="jane.doe@hospital.com",
            specialization="Cardiology",
            years_of_experience=10,
            consultation_fee=200.0,
        )
        db_session.add(doctor)
        db_session.commit()

        result = db_session.query(Doctor).filter(Doctor.id == "api_doc1").first()
        assert result is not None
        assert result.specialization == "Cardiology"
        assert result.consultation_fee == 200.0

    def test_doctor_serialization(self, sample_doctor):
        """Test doctor to_dict serialization."""
        data = sample_doctor.to_dict()
        assert data["full_name"] == "Dr. Robert Smith"
        assert data["specialization"] == "Internal Medicine"
        assert data["is_available"] is True


class TestAppointmentAPI:
    """Tests for appointment endpoints."""

    def test_appointment_creation(self, sample_appointment):
        """Test appointment creation and serialization."""
        data = sample_appointment.to_dict()
        assert data["scheduled_date"] == "2025-06-15"
        assert data["scheduled_time"] == "10:00"
        assert data["status"] == "scheduled"
        assert data["is_video"] is True
