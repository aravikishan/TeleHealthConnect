"""SQLAlchemy ORM models for TeleHealthConnect.

Models: Patient, Doctor, Appointment, Consultation, Prescription, VitalRecord
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Integer, Float, Text, Boolean,
    DateTime, ForeignKey, Enum as SAEnum,
)
from sqlalchemy.orm import relationship

from models.database import Base


def _generate_id() -> str:
    """Generate a short unique identifier."""
    return uuid.uuid4().hex[:12]


def _utcnow() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(timezone.utc)


class Patient(Base):
    """Patient profile with demographics and contact info."""

    __tablename__ = "patients"

    id = Column(String(12), primary_key=True, default=_generate_id)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    phone = Column(String(30), nullable=True)
    date_of_birth = Column(String(10), nullable=True)  # YYYY-MM-DD
    gender = Column(String(20), nullable=True)
    blood_type = Column(String(5), nullable=True)
    address = Column(Text, nullable=True)
    emergency_contact = Column(String(200), nullable=True)
    insurance_id = Column(String(50), nullable=True)
    allergies = Column(Text, nullable=True)  # JSON list
    medical_history = Column(Text, nullable=True)  # JSON list
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    appointments = relationship("Appointment", back_populates="patient", lazy="dynamic")
    vitals = relationship("VitalRecord", back_populates="patient", lazy="dynamic")
    consultations = relationship("Consultation", back_populates="patient", lazy="dynamic")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": f"{self.first_name} {self.last_name}",
            "email": self.email,
            "phone": self.phone,
            "date_of_birth": self.date_of_birth,
            "gender": self.gender,
            "blood_type": self.blood_type,
            "address": self.address,
            "emergency_contact": self.emergency_contact,
            "insurance_id": self.insurance_id,
            "allergies": self.allergies,
            "medical_history": self.medical_history,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Doctor(Base):
    """Doctor profile with specialization and availability."""

    __tablename__ = "doctors"

    id = Column(String(12), primary_key=True, default=_generate_id)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    phone = Column(String(30), nullable=True)
    specialization = Column(String(100), nullable=False)
    license_number = Column(String(50), nullable=True)
    years_of_experience = Column(Integer, default=0)
    bio = Column(Text, nullable=True)
    availability = Column(Text, nullable=True)  # JSON schedule
    consultation_fee = Column(Float, default=0.0)
    rating = Column(Float, default=0.0)
    total_consultations = Column(Integer, default=0)
    is_available = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    appointments = relationship("Appointment", back_populates="doctor", lazy="dynamic")
    consultations = relationship("Consultation", back_populates="doctor", lazy="dynamic")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": f"Dr. {self.first_name} {self.last_name}",
            "email": self.email,
            "phone": self.phone,
            "specialization": self.specialization,
            "license_number": self.license_number,
            "years_of_experience": self.years_of_experience,
            "bio": self.bio,
            "availability": self.availability,
            "consultation_fee": self.consultation_fee,
            "rating": self.rating,
            "total_consultations": self.total_consultations,
            "is_available": self.is_available,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Appointment(Base):
    """Scheduled appointment between patient and doctor."""

    __tablename__ = "appointments"

    id = Column(String(12), primary_key=True, default=_generate_id)
    patient_id = Column(String(12), ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(String(12), ForeignKey("doctors.id"), nullable=False)
    scheduled_date = Column(String(10), nullable=False)  # YYYY-MM-DD
    scheduled_time = Column(String(5), nullable=False)    # HH:MM
    duration_minutes = Column(Integer, default=30)
    appointment_type = Column(String(50), default="general")
    status = Column(String(20), default="scheduled")
    reason = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    is_video = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="appointments")
    doctor = relationship("Doctor", back_populates="appointments")
    consultation = relationship("Consultation", back_populates="appointment", uselist=False)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        result = {
            "id": self.id,
            "patient_id": self.patient_id,
            "doctor_id": self.doctor_id,
            "scheduled_date": self.scheduled_date,
            "scheduled_time": self.scheduled_time,
            "duration_minutes": self.duration_minutes,
            "appointment_type": self.appointment_type,
            "status": self.status,
            "reason": self.reason,
            "notes": self.notes,
            "is_video": self.is_video,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if self.patient:
            result["patient_name"] = f"{self.patient.first_name} {self.patient.last_name}"
        if self.doctor:
            result["doctor_name"] = f"Dr. {self.doctor.first_name} {self.doctor.last_name}"
        return result


class Consultation(Base):
    """Consultation session linked to an appointment."""

    __tablename__ = "consultations"

    id = Column(String(12), primary_key=True, default=_generate_id)
    appointment_id = Column(String(12), ForeignKey("appointments.id"), nullable=True)
    patient_id = Column(String(12), ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(String(12), ForeignKey("doctors.id"), nullable=False)
    status = Column(String(20), default="scheduled")
    started_at = Column(DateTime, nullable=True)
    ended_at = Column(DateTime, nullable=True)
    chief_complaint = Column(Text, nullable=True)
    symptoms = Column(Text, nullable=True)  # JSON list
    diagnosis = Column(Text, nullable=True)
    diagnosis_code = Column(String(20), nullable=True)  # ICD-10
    treatment_plan = Column(Text, nullable=True)
    clinical_notes = Column(Text, nullable=True)
    follow_up_date = Column(String(10), nullable=True)
    follow_up_notes = Column(Text, nullable=True)
    is_video = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_utcnow)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow)

    # Relationships
    appointment = relationship("Appointment", back_populates="consultation")
    patient = relationship("Patient", back_populates="consultations")
    doctor = relationship("Doctor", back_populates="consultations")
    prescriptions = relationship("Prescription", back_populates="consultation", lazy="dynamic")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        result = {
            "id": self.id,
            "appointment_id": self.appointment_id,
            "patient_id": self.patient_id,
            "doctor_id": self.doctor_id,
            "status": self.status,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "chief_complaint": self.chief_complaint,
            "symptoms": self.symptoms,
            "diagnosis": self.diagnosis,
            "diagnosis_code": self.diagnosis_code,
            "treatment_plan": self.treatment_plan,
            "clinical_notes": self.clinical_notes,
            "follow_up_date": self.follow_up_date,
            "follow_up_notes": self.follow_up_notes,
            "is_video": self.is_video,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if self.patient:
            result["patient_name"] = f"{self.patient.first_name} {self.patient.last_name}"
        if self.doctor:
            result["doctor_name"] = f"Dr. {self.doctor.first_name} {self.doctor.last_name}"
        return result


class Prescription(Base):
    """Prescription issued during a consultation."""

    __tablename__ = "prescriptions"

    id = Column(String(12), primary_key=True, default=_generate_id)
    consultation_id = Column(String(12), ForeignKey("consultations.id"), nullable=False)
    patient_id = Column(String(12), ForeignKey("patients.id"), nullable=False)
    doctor_id = Column(String(12), ForeignKey("doctors.id"), nullable=False)
    medication_name = Column(String(200), nullable=False)
    dosage = Column(String(100), nullable=False)
    frequency = Column(String(100), nullable=False)
    duration = Column(String(100), nullable=True)
    route = Column(String(50), default="oral")
    instructions = Column(Text, nullable=True)
    quantity = Column(Integer, default=1)
    refills = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    prescribed_date = Column(String(10), nullable=True)
    created_at = Column(DateTime, default=_utcnow)

    # Relationships
    consultation = relationship("Consultation", back_populates="prescriptions")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "consultation_id": self.consultation_id,
            "patient_id": self.patient_id,
            "doctor_id": self.doctor_id,
            "medication_name": self.medication_name,
            "dosage": self.dosage,
            "frequency": self.frequency,
            "duration": self.duration,
            "route": self.route,
            "instructions": self.instructions,
            "quantity": self.quantity,
            "refills": self.refills,
            "is_active": self.is_active,
            "prescribed_date": self.prescribed_date,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class VitalRecord(Base):
    """Vital signs measurement for a patient."""

    __tablename__ = "vital_records"

    id = Column(String(12), primary_key=True, default=_generate_id)
    patient_id = Column(String(12), ForeignKey("patients.id"), nullable=False)
    recorded_by = Column(String(12), nullable=True)  # doctor_id or self
    systolic_bp = Column(Float, nullable=True)
    diastolic_bp = Column(Float, nullable=True)
    heart_rate = Column(Float, nullable=True)
    temperature = Column(Float, nullable=True)
    spo2 = Column(Float, nullable=True)
    weight = Column(Float, nullable=True)
    respiratory_rate = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)
    recorded_at = Column(DateTime, default=_utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="vitals")

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "recorded_by": self.recorded_by,
            "systolic_bp": self.systolic_bp,
            "diastolic_bp": self.diastolic_bp,
            "heart_rate": self.heart_rate,
            "temperature": self.temperature,
            "spo2": self.spo2,
            "weight": self.weight,
            "respiratory_rate": self.respiratory_rate,
            "notes": self.notes,
            "recorded_at": self.recorded_at.isoformat() if self.recorded_at else None,
        }

    def check_ranges(self) -> list:
        """Return list of vitals outside normal range."""
        import config as cfg
        alerts = []
        ranges = cfg.VITAL_RANGES
        checks = [
            ("systolic_bp", self.systolic_bp),
            ("diastolic_bp", self.diastolic_bp),
            ("heart_rate", self.heart_rate),
            ("temperature", self.temperature),
            ("spo2", self.spo2),
            ("weight", self.weight),
            ("respiratory_rate", self.respiratory_rate),
        ]
        for key, value in checks:
            if value is not None and key in ranges:
                r = ranges[key]
                if value < r["min"] or value > r["max"]:
                    status = "low" if value < r["min"] else "high"
                    alerts.append({
                        "vital": r["label"],
                        "value": value,
                        "unit": r["unit"],
                        "status": status,
                        "normal_range": f"{r['min']}-{r['max']}",
                    })
        return alerts
