"""Model tests for TeleHealthConnect."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from models.schemas import (
    Patient, Doctor, Appointment, Consultation,
    Prescription, VitalRecord, _generate_id,
)


class TestPatientModel:
    """Tests for the Patient model."""

    def test_patient_fields(self, sample_patient):
        """Test patient has all expected fields."""
        assert sample_patient.first_name == "Alice"
        assert sample_patient.last_name == "Johnson"
        assert sample_patient.blood_type == "A+"
        assert sample_patient.allergies == "Penicillin"
        assert sample_patient.is_active is True

    def test_patient_to_dict(self, sample_patient):
        """Test patient serialization."""
        data = sample_patient.to_dict()
        assert isinstance(data, dict)
        assert "id" in data
        assert "full_name" in data
        assert data["full_name"] == "Alice Johnson"
        assert "created_at" in data


class TestDoctorModel:
    """Tests for the Doctor model."""

    def test_doctor_fields(self, sample_doctor):
        """Test doctor has all expected fields."""
        assert sample_doctor.specialization == "Internal Medicine"
        assert sample_doctor.years_of_experience == 15
        assert sample_doctor.consultation_fee == 150.0
        assert sample_doctor.rating == 4.8

    def test_doctor_to_dict(self, sample_doctor):
        """Test doctor serialization includes Dr. prefix."""
        data = sample_doctor.to_dict()
        assert data["full_name"].startswith("Dr.")


class TestVitalRecordModel:
    """Tests for the VitalRecord model."""

    def test_vitals_fields(self, sample_vitals):
        """Test vital record has all measurement fields."""
        assert sample_vitals.systolic_bp == 120.0
        assert sample_vitals.diastolic_bp == 80.0
        assert sample_vitals.heart_rate == 72.0
        assert sample_vitals.temperature == 36.6
        assert sample_vitals.spo2 == 98.0
        assert sample_vitals.weight == 70.0

    def test_vitals_normal_range(self, sample_vitals):
        """Test that normal vitals produce no alerts."""
        alerts = sample_vitals.check_ranges()
        assert isinstance(alerts, list)
        assert len(alerts) == 0

    def test_vitals_abnormal_range(self, db_session, sample_patient):
        """Test that abnormal vitals produce alerts."""
        abnormal = VitalRecord(
            id="vit_abn",
            patient_id=sample_patient.id,
            systolic_bp=180.0,
            heart_rate=120.0,
            spo2=88.0,
        )
        db_session.add(abnormal)
        db_session.commit()

        alerts = abnormal.check_ranges()
        assert len(alerts) >= 2
        vital_names = [a["vital"] for a in alerts]
        assert "Systolic BP" in vital_names
        assert "SpO2" in vital_names

    def test_vitals_to_dict(self, sample_vitals):
        """Test vital record serialization."""
        data = sample_vitals.to_dict()
        assert "systolic_bp" in data
        assert "heart_rate" in data
        assert "recorded_at" in data


class TestHelpers:
    """Tests for model helper functions."""

    def test_generate_id_length(self):
        """Test that generated IDs are 12 characters."""
        uid = _generate_id()
        assert len(uid) == 12
        assert uid.isalnum()

    def test_generate_id_uniqueness(self):
        """Test that generated IDs are unique."""
        ids = {_generate_id() for _ in range(100)}
        assert len(ids) == 100
