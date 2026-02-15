"""Service layer tests for TeleHealthConnect."""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from services.appointment import AppointmentService, SchedulingConflictError
from services.consultation import ConsultationService
from models.schemas import Appointment, Consultation, Prescription, VitalRecord


class TestAppointmentService:
    """Tests for the appointment scheduling service."""

    def test_create_appointment(self, db_session, sample_patient, sample_doctor):
        """Test successful appointment creation."""
        svc = AppointmentService(db_session)
        result = svc.create_appointment(
            patient_id=sample_patient.id,
            doctor_id=sample_doctor.id,
            scheduled_date="2025-07-01",
            scheduled_time="10:00",
            duration_minutes=30,
        )
        assert result["status"] == "scheduled"
        assert result["patient_id"] == sample_patient.id
        assert result["doctor_id"] == sample_doctor.id

    def test_scheduling_conflict(self, db_session, sample_patient, sample_doctor):
        """Test that overlapping appointments are detected."""
        svc = AppointmentService(db_session)
        svc.create_appointment(
            patient_id=sample_patient.id,
            doctor_id=sample_doctor.id,
            scheduled_date="2025-07-02",
            scheduled_time="14:00",
            duration_minutes=30,
        )
        with pytest.raises(SchedulingConflictError):
            svc.create_appointment(
                patient_id=sample_patient.id,
                doctor_id=sample_doctor.id,
                scheduled_date="2025-07-02",
                scheduled_time="14:15",
                duration_minutes=30,
            )

    def test_cancel_appointment(self, db_session, sample_appointment):
        """Test appointment cancellation."""
        svc = AppointmentService(db_session)
        result = svc.cancel_appointment(sample_appointment.id, "Patient request")
        assert result["status"] == "cancelled"

    def test_cancel_already_cancelled(self, db_session, sample_appointment):
        """Test that cancelling an already-cancelled appointment raises error."""
        svc = AppointmentService(db_session)
        svc.cancel_appointment(sample_appointment.id)
        with pytest.raises(ValueError):
            svc.cancel_appointment(sample_appointment.id)

    def test_get_available_slots(self, db_session, sample_doctor):
        """Test available slot generation."""
        svc = AppointmentService(db_session)
        slots = svc.get_available_slots(sample_doctor.id, "2025-08-01")
        assert isinstance(slots, list)
        assert len(slots) > 0
        # All slots should be in HH:MM format
        for slot in slots:
            assert ":" in slot
            hour = int(slot.split(":")[0])
            assert 8 <= hour < 18

    def test_working_hours_validation(self, db_session, sample_patient, sample_doctor):
        """Test appointment outside working hours is rejected."""
        svc = AppointmentService(db_session)
        with pytest.raises(ValueError, match="between"):
            svc.create_appointment(
                patient_id=sample_patient.id,
                doctor_id=sample_doctor.id,
                scheduled_date="2025-07-03",
                scheduled_time="06:00",
            )

    def test_appointment_stats(self, db_session, sample_appointment):
        """Test appointment statistics calculation."""
        svc = AppointmentService(db_session)
        stats = svc.get_stats()
        assert stats["total"] >= 1
        assert stats["scheduled"] >= 1
        assert "completion_rate" in stats

    def test_time_to_minutes(self):
        """Test time string to minutes conversion."""
        assert AppointmentService._time_to_minutes("08:00") == 480
        assert AppointmentService._time_to_minutes("14:30") == 870
        assert AppointmentService._time_to_minutes("00:00") == 0


class TestConsultationService:
    """Tests for the consultation service."""

    def test_start_consultation(self, db_session, sample_patient, sample_doctor):
        """Test starting a consultation directly."""
        svc = ConsultationService(db_session)
        result = svc.start_consultation(
            patient_id=sample_patient.id,
            doctor_id=sample_doctor.id,
            chief_complaint="Fever and cough",
        )
        assert result["status"] == "in_progress"
        assert result["chief_complaint"] == "Fever and cough"

    def test_start_consultation_from_appointment(
        self, db_session, sample_appointment
    ):
        """Test starting a consultation from an existing appointment."""
        svc = ConsultationService(db_session)
        result = svc.start_consultation(appointment_id=sample_appointment.id)
        assert result["status"] == "in_progress"
        assert result["appointment_id"] == sample_appointment.id

    def test_end_consultation(self, db_session, sample_consultation):
        """Test ending a consultation."""
        svc = ConsultationService(db_session)
        result = svc.end_consultation(
            sample_consultation.id,
            diagnosis="Tension headache",
            treatment_plan="Rest and hydration",
        )
        assert result["status"] == "completed"
        assert result["diagnosis"] == "Tension headache"

    def test_add_prescription(self, db_session, sample_consultation):
        """Test adding a prescription to a consultation."""
        svc = ConsultationService(db_session)
        result = svc.add_prescription(
            consultation_id=sample_consultation.id,
            medication_name="Ibuprofen",
            dosage="400mg",
            frequency="3 times daily",
            duration="5 days",
        )
        assert result["medication_name"] == "Ibuprofen"
        assert result["dosage"] == "400mg"

    def test_record_vitals(self, db_session, sample_patient):
        """Test recording vital signs."""
        svc = ConsultationService(db_session)
        result = svc.record_vitals(
            patient_id=sample_patient.id,
            systolic_bp=120.0,
            diastolic_bp=80.0,
            heart_rate=72.0,
            temperature=36.6,
            spo2=98.0,
        )
        assert result["systolic_bp"] == 120.0
        assert result["heart_rate"] == 72.0
        assert "alerts" in result

    def test_record_vitals_with_alerts(self, db_session, sample_patient):
        """Test that abnormal vitals trigger alerts."""
        svc = ConsultationService(db_session)
        result = svc.record_vitals(
            patient_id=sample_patient.id,
            systolic_bp=180.0,
            spo2=85.0,
        )
        assert len(result["alerts"]) >= 2

    def test_dashboard_stats(self, db_session, sample_consultation):
        """Test dashboard statistics aggregation."""
        svc = ConsultationService(db_session)
        stats = svc.get_dashboard_stats()
        assert stats["total_patients"] >= 1
        assert stats["total_doctors"] >= 1
        assert stats["total_consultations"] >= 1
        assert "recent_consultations" in stats
