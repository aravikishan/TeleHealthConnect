"""Consultation session management service.

Handles video consultation sessions, clinical notes, diagnosis,
and prescription generation linked to appointments.
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from models.schemas import (
    Consultation, Prescription, Appointment, Patient, Doctor, VitalRecord,
)


class ConsultationService:
    """Service layer for consultation management."""

    def __init__(self, db: Session):
        self.db = db

    def list_consultations(
        self,
        patient_id: Optional[str] = None,
        doctor_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """List consultations with optional filters."""
        query = self.db.query(Consultation)

        if patient_id:
            query = query.filter(Consultation.patient_id == patient_id)
        if doctor_id:
            query = query.filter(Consultation.doctor_id == doctor_id)
        if status:
            query = query.filter(Consultation.status == status)

        query = query.order_by(Consultation.created_at.desc())
        consultations = query.offset(offset).limit(limit).all()
        return [c.to_dict() for c in consultations]

    def get_consultation(self, consultation_id: str) -> Optional[dict]:
        """Get a single consultation with prescriptions."""
        consult = self.db.query(Consultation).filter(
            Consultation.id == consultation_id
        ).first()
        if not consult:
            return None
        result = consult.to_dict()
        result["prescriptions"] = [
            p.to_dict() for p in consult.prescriptions.all()
        ]
        return result

    def start_consultation(
        self,
        appointment_id: Optional[str] = None,
        patient_id: Optional[str] = None,
        doctor_id: Optional[str] = None,
        chief_complaint: str = "",
        is_video: bool = True,
    ) -> dict:
        """Start a new consultation session."""
        if appointment_id:
            appointment = self.db.query(Appointment).filter(
                Appointment.id == appointment_id
            ).first()
            if not appointment:
                raise ValueError(f"Appointment {appointment_id} not found")
            patient_id = appointment.patient_id
            doctor_id = appointment.doctor_id
            appointment.status = "in_progress"

        if not patient_id or not doctor_id:
            raise ValueError("Patient ID and Doctor ID are required")

        # Validate patient and doctor
        patient = self.db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise ValueError(f"Patient {patient_id} not found")

        doctor = self.db.query(Doctor).filter(Doctor.id == doctor_id).first()
        if not doctor:
            raise ValueError(f"Doctor {doctor_id} not found")

        consultation = Consultation(
            appointment_id=appointment_id,
            patient_id=patient_id,
            doctor_id=doctor_id,
            status="in_progress",
            started_at=datetime.now(timezone.utc),
            chief_complaint=chief_complaint,
            is_video=is_video,
        )
        self.db.add(consultation)
        self.db.commit()
        self.db.refresh(consultation)
        return consultation.to_dict()

    def update_notes(
        self,
        consultation_id: str,
        clinical_notes: Optional[str] = None,
        symptoms: Optional[str] = None,
        diagnosis: Optional[str] = None,
        diagnosis_code: Optional[str] = None,
        treatment_plan: Optional[str] = None,
    ) -> dict:
        """Update clinical notes for a consultation."""
        consult = self.db.query(Consultation).filter(
            Consultation.id == consultation_id
        ).first()
        if not consult:
            raise ValueError(f"Consultation {consultation_id} not found")

        if clinical_notes is not None:
            consult.clinical_notes = clinical_notes
        if symptoms is not None:
            consult.symptoms = symptoms
        if diagnosis is not None:
            consult.diagnosis = diagnosis
        if diagnosis_code is not None:
            consult.diagnosis_code = diagnosis_code
        if treatment_plan is not None:
            consult.treatment_plan = treatment_plan

        self.db.commit()
        self.db.refresh(consult)
        return consult.to_dict()

    def end_consultation(
        self,
        consultation_id: str,
        diagnosis: Optional[str] = None,
        treatment_plan: Optional[str] = None,
        follow_up_date: Optional[str] = None,
        follow_up_notes: Optional[str] = None,
    ) -> dict:
        """End a consultation session."""
        consult = self.db.query(Consultation).filter(
            Consultation.id == consultation_id
        ).first()
        if not consult:
            raise ValueError(f"Consultation {consultation_id} not found")

        consult.status = "completed"
        consult.ended_at = datetime.now(timezone.utc)

        if diagnosis:
            consult.diagnosis = diagnosis
        if treatment_plan:
            consult.treatment_plan = treatment_plan
        if follow_up_date:
            consult.follow_up_date = follow_up_date
        if follow_up_notes:
            consult.follow_up_notes = follow_up_notes

        # Update related appointment
        if consult.appointment_id:
            appointment = self.db.query(Appointment).filter(
                Appointment.id == consult.appointment_id
            ).first()
            if appointment:
                appointment.status = "completed"

        # Increment doctor consultation count
        doctor = self.db.query(Doctor).filter(
            Doctor.id == consult.doctor_id
        ).first()
        if doctor:
            doctor.total_consultations = (doctor.total_consultations or 0) + 1

        self.db.commit()
        self.db.refresh(consult)
        return consult.to_dict()

    def add_prescription(
        self,
        consultation_id: str,
        medication_name: str,
        dosage: str,
        frequency: str,
        duration: str = "",
        route: str = "oral",
        instructions: str = "",
        quantity: int = 1,
        refills: int = 0,
    ) -> dict:
        """Add a prescription to a consultation."""
        consult = self.db.query(Consultation).filter(
            Consultation.id == consultation_id
        ).first()
        if not consult:
            raise ValueError(f"Consultation {consultation_id} not found")

        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

        prescription = Prescription(
            consultation_id=consultation_id,
            patient_id=consult.patient_id,
            doctor_id=consult.doctor_id,
            medication_name=medication_name,
            dosage=dosage,
            frequency=frequency,
            duration=duration,
            route=route,
            instructions=instructions,
            quantity=quantity,
            refills=refills,
            prescribed_date=today,
        )
        self.db.add(prescription)
        self.db.commit()
        self.db.refresh(prescription)
        return prescription.to_dict()

    def get_prescriptions(
        self,
        patient_id: Optional[str] = None,
        consultation_id: Optional[str] = None,
        active_only: bool = False,
    ) -> list[dict]:
        """Get prescriptions with optional filters."""
        query = self.db.query(Prescription)

        if patient_id:
            query = query.filter(Prescription.patient_id == patient_id)
        if consultation_id:
            query = query.filter(Prescription.consultation_id == consultation_id)
        if active_only:
            query = query.filter(Prescription.is_active == True)

        prescriptions = query.order_by(Prescription.created_at.desc()).all()
        return [p.to_dict() for p in prescriptions]

    def record_vitals(
        self,
        patient_id: str,
        recorded_by: Optional[str] = None,
        systolic_bp: Optional[float] = None,
        diastolic_bp: Optional[float] = None,
        heart_rate: Optional[float] = None,
        temperature: Optional[float] = None,
        spo2: Optional[float] = None,
        weight: Optional[float] = None,
        respiratory_rate: Optional[float] = None,
        notes: str = "",
    ) -> dict:
        """Record vital signs for a patient."""
        patient = self.db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise ValueError(f"Patient {patient_id} not found")

        vital = VitalRecord(
            patient_id=patient_id,
            recorded_by=recorded_by,
            systolic_bp=systolic_bp,
            diastolic_bp=diastolic_bp,
            heart_rate=heart_rate,
            temperature=temperature,
            spo2=spo2,
            weight=weight,
            respiratory_rate=respiratory_rate,
            notes=notes,
        )
        self.db.add(vital)
        self.db.commit()
        self.db.refresh(vital)

        result = vital.to_dict()
        result["alerts"] = vital.check_ranges()
        return result

    def get_patient_vitals(
        self, patient_id: str, limit: int = 20
    ) -> list[dict]:
        """Get recent vital records for a patient."""
        vitals = self.db.query(VitalRecord).filter(
            VitalRecord.patient_id == patient_id
        ).order_by(VitalRecord.recorded_at.desc()).limit(limit).all()
        return [v.to_dict() for v in vitals]

    def get_dashboard_stats(self) -> dict:
        """Get overview statistics for the dashboard."""
        total_patients = self.db.query(Patient).count()
        total_doctors = self.db.query(Doctor).count()
        total_consultations = self.db.query(Consultation).count()
        active_consultations = self.db.query(Consultation).filter(
            Consultation.status == "in_progress"
        ).count()
        completed_consultations = self.db.query(Consultation).filter(
            Consultation.status == "completed"
        ).count()
        total_prescriptions = self.db.query(Prescription).count()
        total_vitals = self.db.query(VitalRecord).count()
        total_appointments = self.db.query(Appointment).count()
        upcoming_appointments = self.db.query(Appointment).filter(
            Appointment.status.in_(["scheduled", "confirmed"])
        ).count()

        # Recent consultations
        recent = self.db.query(Consultation).order_by(
            Consultation.created_at.desc()
        ).limit(5).all()

        return {
            "total_patients": total_patients,
            "total_doctors": total_doctors,
            "total_consultations": total_consultations,
            "active_consultations": active_consultations,
            "completed_consultations": completed_consultations,
            "total_prescriptions": total_prescriptions,
            "total_vitals": total_vitals,
            "total_appointments": total_appointments,
            "upcoming_appointments": upcoming_appointments,
            "recent_consultations": [c.to_dict() for c in recent],
        }
