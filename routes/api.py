"""REST API routes for TeleHealthConnect.

Endpoints for patients, doctors, appointments, consultations,
vitals, and prescriptions.
"""

import json
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from models.database import get_db
from models.schemas import Patient, Doctor, Appointment, Consultation, VitalRecord
from services.appointment import AppointmentService, SchedulingConflictError
from services.consultation import ConsultationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["api"])


# --------------- Pydantic request models ---------------

class PatientCreate(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    blood_type: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    insurance_id: Optional[str] = None
    allergies: Optional[str] = None
    medical_history: Optional[str] = None


class PatientUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    emergency_contact: Optional[str] = None
    insurance_id: Optional[str] = None
    allergies: Optional[str] = None
    medical_history: Optional[str] = None


class DoctorCreate(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    specialization: str
    license_number: Optional[str] = None
    years_of_experience: int = 0
    bio: Optional[str] = None
    consultation_fee: float = 0.0


class AppointmentCreate(BaseModel):
    patient_id: str
    doctor_id: str
    scheduled_date: str
    scheduled_time: str
    duration_minutes: int = 30
    appointment_type: str = "general"
    reason: str = ""
    is_video: bool = True


class ConsultationStart(BaseModel):
    appointment_id: Optional[str] = None
    patient_id: Optional[str] = None
    doctor_id: Optional[str] = None
    chief_complaint: str = ""
    is_video: bool = True


class ConsultationNotesUpdate(BaseModel):
    clinical_notes: Optional[str] = None
    symptoms: Optional[str] = None
    diagnosis: Optional[str] = None
    diagnosis_code: Optional[str] = None
    treatment_plan: Optional[str] = None


class ConsultationEnd(BaseModel):
    diagnosis: Optional[str] = None
    treatment_plan: Optional[str] = None
    follow_up_date: Optional[str] = None
    follow_up_notes: Optional[str] = None


class PrescriptionCreate(BaseModel):
    medication_name: str
    dosage: str
    frequency: str
    duration: str = ""
    route: str = "oral"
    instructions: str = ""
    quantity: int = 1
    refills: int = 0


class VitalsCreate(BaseModel):
    patient_id: str
    recorded_by: Optional[str] = None
    systolic_bp: Optional[float] = None
    diastolic_bp: Optional[float] = None
    heart_rate: Optional[float] = None
    temperature: Optional[float] = None
    spo2: Optional[float] = None
    weight: Optional[float] = None
    respiratory_rate: Optional[float] = None
    notes: str = ""


# --------------- Dashboard ---------------

@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    """Get dashboard statistics and overview."""
    svc = ConsultationService(db)
    appt_svc = AppointmentService(db)
    stats = svc.get_dashboard_stats()
    stats["appointment_stats"] = appt_svc.get_stats()
    return stats


# --------------- Patients ---------------

@router.get("/patients")
def list_patients(
    search: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List all patients with optional search."""
    query = db.query(Patient).filter(Patient.is_active == True)
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            (Patient.first_name.ilike(pattern))
            | (Patient.last_name.ilike(pattern))
            | (Patient.email.ilike(pattern))
        )
    query = query.order_by(Patient.created_at.desc())
    patients = query.offset(offset).limit(limit).all()
    return {"patients": [p.to_dict() for p in patients], "count": len(patients)}


@router.get("/patients/{patient_id}")
def get_patient(patient_id: str, db: Session = Depends(get_db)):
    """Get a single patient by ID."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient.to_dict()


@router.post("/patients", status_code=201)
def create_patient(data: PatientCreate, db: Session = Depends(get_db)):
    """Register a new patient."""
    existing = db.query(Patient).filter(Patient.email == data.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    patient = Patient(**data.model_dump())
    db.add(patient)
    db.commit()
    db.refresh(patient)
    logger.info("Created patient: %s %s", patient.first_name, patient.last_name)
    return patient.to_dict()


@router.put("/patients/{patient_id}")
def update_patient(
    patient_id: str, data: PatientUpdate, db: Session = Depends(get_db)
):
    """Update patient profile."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    updates = data.model_dump(exclude_unset=True)
    for key, value in updates.items():
        if value is not None:
            setattr(patient, key, value)

    db.commit()
    db.refresh(patient)
    return patient.to_dict()


@router.delete("/patients/{patient_id}")
def deactivate_patient(patient_id: str, db: Session = Depends(get_db)):
    """Soft-delete (deactivate) a patient."""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient.is_active = False
    db.commit()
    return {"message": "Patient deactivated", "id": patient_id}


# --------------- Doctors ---------------

@router.get("/doctors")
def list_doctors(
    specialization: Optional[str] = None,
    available_only: bool = False,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List all doctors with optional filters."""
    query = db.query(Doctor).filter(Doctor.is_active == True)
    if specialization:
        query = query.filter(Doctor.specialization == specialization)
    if available_only:
        query = query.filter(Doctor.is_available == True)
    query = query.order_by(Doctor.last_name)
    doctors = query.offset(offset).limit(limit).all()
    return {"doctors": [d.to_dict() for d in doctors], "count": len(doctors)}


@router.get("/doctors/{doctor_id}")
def get_doctor(doctor_id: str, db: Session = Depends(get_db)):
    """Get a single doctor by ID."""
    doctor = db.query(Doctor).filter(Doctor.id == doctor_id).first()
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    return doctor.to_dict()


@router.post("/doctors", status_code=201)
def create_doctor(data: DoctorCreate, db: Session = Depends(get_db)):
    """Register a new doctor."""
    existing = db.query(Doctor).filter(Doctor.email == data.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    doctor = Doctor(**data.model_dump())
    db.add(doctor)
    db.commit()
    db.refresh(doctor)
    logger.info("Created doctor: Dr. %s %s", doctor.first_name, doctor.last_name)
    return doctor.to_dict()


@router.get("/doctors/{doctor_id}/schedule")
def get_doctor_schedule(
    doctor_id: str,
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    db: Session = Depends(get_db),
):
    """Get a doctor's schedule for a specific date."""
    svc = AppointmentService(db)
    return svc.get_doctor_schedule(doctor_id, date)


@router.get("/doctors/{doctor_id}/slots")
def get_available_slots(
    doctor_id: str,
    date: str = Query(..., description="Date in YYYY-MM-DD format"),
    db: Session = Depends(get_db),
):
    """Get available time slots for a doctor on a date."""
    svc = AppointmentService(db)
    slots = svc.get_available_slots(doctor_id, date)
    return {"doctor_id": doctor_id, "date": date, "slots": slots}


# --------------- Appointments ---------------

@router.get("/appointments")
def list_appointments(
    patient_id: Optional[str] = None,
    doctor_id: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List appointments with optional filters."""
    svc = AppointmentService(db)
    appointments = svc.list_appointments(
        patient_id=patient_id,
        doctor_id=doctor_id,
        status=status,
        date_from=date_from,
        date_to=date_to,
        limit=limit,
        offset=offset,
    )
    return {"appointments": appointments, "count": len(appointments)}


@router.get("/appointments/{appointment_id}")
def get_appointment(appointment_id: str, db: Session = Depends(get_db)):
    """Get a single appointment by ID."""
    svc = AppointmentService(db)
    appt = svc.get_appointment(appointment_id)
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return appt


@router.post("/appointments", status_code=201)
def create_appointment(data: AppointmentCreate, db: Session = Depends(get_db)):
    """Book a new appointment."""
    svc = AppointmentService(db)
    try:
        result = svc.create_appointment(**data.model_dump())
        return result
    except SchedulingConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/appointments/{appointment_id}/cancel")
def cancel_appointment(
    appointment_id: str,
    reason: str = "",
    db: Session = Depends(get_db),
):
    """Cancel an appointment."""
    svc = AppointmentService(db)
    try:
        return svc.cancel_appointment(appointment_id, reason)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/appointments/{appointment_id}/status")
def update_appointment_status(
    appointment_id: str,
    status: str = Query(...),
    db: Session = Depends(get_db),
):
    """Update appointment status."""
    svc = AppointmentService(db)
    try:
        return svc.update_status(appointment_id, status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# --------------- Consultations ---------------

@router.get("/consultations")
def list_consultations(
    patient_id: Optional[str] = None,
    doctor_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List consultations with optional filters."""
    svc = ConsultationService(db)
    consultations = svc.list_consultations(
        patient_id=patient_id,
        doctor_id=doctor_id,
        status=status,
        limit=limit,
        offset=offset,
    )
    return {"consultations": consultations, "count": len(consultations)}


@router.get("/consultations/{consultation_id}")
def get_consultation(consultation_id: str, db: Session = Depends(get_db)):
    """Get a single consultation with prescriptions."""
    svc = ConsultationService(db)
    result = svc.get_consultation(consultation_id)
    if not result:
        raise HTTPException(status_code=404, detail="Consultation not found")
    return result


@router.post("/consultations", status_code=201)
def start_consultation(data: ConsultationStart, db: Session = Depends(get_db)):
    """Start a new consultation session."""
    svc = ConsultationService(db)
    try:
        return svc.start_consultation(**data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/consultations/{consultation_id}/notes")
def update_consultation_notes(
    consultation_id: str,
    data: ConsultationNotesUpdate,
    db: Session = Depends(get_db),
):
    """Update clinical notes for a consultation."""
    svc = ConsultationService(db)
    try:
        return svc.update_notes(consultation_id, **data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.put("/consultations/{consultation_id}/end")
def end_consultation(
    consultation_id: str,
    data: ConsultationEnd,
    db: Session = Depends(get_db),
):
    """End a consultation session."""
    svc = ConsultationService(db)
    try:
        return svc.end_consultation(consultation_id, **data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# --------------- Prescriptions ---------------

@router.post("/consultations/{consultation_id}/prescriptions", status_code=201)
def add_prescription(
    consultation_id: str,
    data: PrescriptionCreate,
    db: Session = Depends(get_db),
):
    """Add a prescription to a consultation."""
    svc = ConsultationService(db)
    try:
        return svc.add_prescription(consultation_id, **data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/prescriptions")
def list_prescriptions(
    patient_id: Optional[str] = None,
    consultation_id: Optional[str] = None,
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    """List prescriptions with optional filters."""
    svc = ConsultationService(db)
    prescriptions = svc.get_prescriptions(
        patient_id=patient_id,
        consultation_id=consultation_id,
        active_only=active_only,
    )
    return {"prescriptions": prescriptions, "count": len(prescriptions)}


# --------------- Vitals ---------------

@router.post("/vitals", status_code=201)
def record_vitals(data: VitalsCreate, db: Session = Depends(get_db)):
    """Record vital signs for a patient."""
    svc = ConsultationService(db)
    try:
        return svc.record_vitals(**data.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/vitals/{patient_id}")
def get_patient_vitals(
    patient_id: str,
    limit: int = Query(default=20, le=100),
    db: Session = Depends(get_db),
):
    """Get recent vital records for a patient."""
    svc = ConsultationService(db)
    vitals = svc.get_patient_vitals(patient_id, limit=limit)
    return {"patient_id": patient_id, "vitals": vitals, "count": len(vitals)}


# --------------- Specializations ---------------

@router.get("/specializations")
def list_specializations():
    """List available medical specializations."""
    import config as cfg
    return {"specializations": cfg.SPECIALIZATIONS}


# --------------- Health check ---------------

@router.get("/health")
def health_check():
    """API health check endpoint."""
    return {"status": "healthy", "service": "TeleHealthConnect", "version": "1.0.0"}
