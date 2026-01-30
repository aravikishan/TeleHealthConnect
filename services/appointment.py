"""Appointment scheduling service with conflict detection.

Handles creation, rescheduling, cancellation, and conflict detection
for appointments between patients and doctors.
"""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session

from models.schemas import Appointment, Doctor, Patient


class SchedulingConflictError(Exception):
    """Raised when an appointment time conflicts with an existing booking."""
    pass


class AppointmentService:
    """Service layer for appointment management."""

    def __init__(self, db: Session):
        self.db = db

    def list_appointments(
        self,
        patient_id: Optional[str] = None,
        doctor_id: Optional[str] = None,
        status: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """List appointments with optional filters."""
        query = self.db.query(Appointment)

        if patient_id:
            query = query.filter(Appointment.patient_id == patient_id)
        if doctor_id:
            query = query.filter(Appointment.doctor_id == doctor_id)
        if status:
            query = query.filter(Appointment.status == status)
        if date_from:
            query = query.filter(Appointment.scheduled_date >= date_from)
        if date_to:
            query = query.filter(Appointment.scheduled_date <= date_to)

        query = query.order_by(
            Appointment.scheduled_date.desc(),
            Appointment.scheduled_time.desc(),
        )
        appointments = query.offset(offset).limit(limit).all()
        return [a.to_dict() for a in appointments]

    def get_appointment(self, appointment_id: str) -> Optional[dict]:
        """Get a single appointment by ID."""
        appt = self.db.query(Appointment).filter(
            Appointment.id == appointment_id
        ).first()
        return appt.to_dict() if appt else None

    def create_appointment(
        self,
        patient_id: str,
        doctor_id: str,
        scheduled_date: str,
        scheduled_time: str,
        duration_minutes: int = 30,
        appointment_type: str = "general",
        reason: str = "",
        is_video: bool = True,
    ) -> dict:
        """Create a new appointment after checking for conflicts."""
        # Validate patient and doctor exist
        patient = self.db.query(Patient).filter(Patient.id == patient_id).first()
        if not patient:
            raise ValueError(f"Patient {patient_id} not found")

        doctor = self.db.query(Doctor).filter(Doctor.id == doctor_id).first()
        if not doctor:
            raise ValueError(f"Doctor {doctor_id} not found")

        if not doctor.is_available:
            raise ValueError(f"Doctor {doctor_id} is not currently available")

        # Check for scheduling conflicts
        conflicts = self.check_conflicts(
            doctor_id, scheduled_date, scheduled_time, duration_minutes
        )
        if conflicts:
            conflict_times = ", ".join(
                f"{c['scheduled_time']}" for c in conflicts
            )
            raise SchedulingConflictError(
                f"Time conflict with existing appointments at: {conflict_times}"
            )

        # Validate working hours
        hour = int(scheduled_time.split(":")[0])
        import config as cfg
        if hour < cfg.WORKING_HOURS_START or hour >= cfg.WORKING_HOURS_END:
            raise ValueError(
                f"Appointment must be between {cfg.WORKING_HOURS_START}:00 "
                f"and {cfg.WORKING_HOURS_END}:00"
            )

        appointment = Appointment(
            patient_id=patient_id,
            doctor_id=doctor_id,
            scheduled_date=scheduled_date,
            scheduled_time=scheduled_time,
            duration_minutes=duration_minutes,
            appointment_type=appointment_type,
            reason=reason,
            is_video=is_video,
            status="scheduled",
        )
        self.db.add(appointment)
        self.db.commit()
        self.db.refresh(appointment)
        return appointment.to_dict()

    def check_conflicts(
        self,
        doctor_id: str,
        date: str,
        time: str,
        duration: int = 30,
        exclude_id: Optional[str] = None,
    ) -> list[dict]:
        """Check for scheduling conflicts with the doctor on given date/time."""
        import config as cfg

        existing = self.db.query(Appointment).filter(
            Appointment.doctor_id == doctor_id,
            Appointment.scheduled_date == date,
            Appointment.status.in_(["scheduled", "confirmed"]),
        ).all()

        if exclude_id:
            existing = [a for a in existing if a.id != exclude_id]

        new_start = self._time_to_minutes(time)
        new_end = new_start + duration + cfg.BUFFER_BETWEEN_APPOINTMENTS_MINUTES

        conflicts = []
        for appt in existing:
            appt_start = self._time_to_minutes(appt.scheduled_time)
            appt_end = appt_start + appt.duration_minutes + cfg.BUFFER_BETWEEN_APPOINTMENTS_MINUTES

            if new_start < appt_end and new_end > appt_start:
                conflicts.append(appt.to_dict())

        return conflicts

    def cancel_appointment(self, appointment_id: str, reason: str = "") -> dict:
        """Cancel an appointment."""
        appt = self.db.query(Appointment).filter(
            Appointment.id == appointment_id
        ).first()
        if not appt:
            raise ValueError(f"Appointment {appointment_id} not found")

        if appt.status in ("completed", "cancelled"):
            raise ValueError(f"Cannot cancel appointment with status: {appt.status}")

        appt.status = "cancelled"
        if reason:
            appt.notes = (appt.notes or "") + f"\nCancellation reason: {reason}"
        self.db.commit()
        self.db.refresh(appt)
        return appt.to_dict()

    def update_status(self, appointment_id: str, status: str) -> dict:
        """Update appointment status."""
        valid_statuses = [
            "scheduled", "confirmed", "in_progress", "completed",
            "cancelled", "no_show",
        ]
        if status not in valid_statuses:
            raise ValueError(f"Invalid status: {status}")

        appt = self.db.query(Appointment).filter(
            Appointment.id == appointment_id
        ).first()
        if not appt:
            raise ValueError(f"Appointment {appointment_id} not found")

        appt.status = status
        self.db.commit()
        self.db.refresh(appt)
        return appt.to_dict()

    def get_available_slots(
        self, doctor_id: str, date: str
    ) -> list[str]:
        """Get available time slots for a doctor on a given date."""
        import config as cfg

        existing = self.db.query(Appointment).filter(
            Appointment.doctor_id == doctor_id,
            Appointment.scheduled_date == date,
            Appointment.status.in_(["scheduled", "confirmed"]),
        ).all()

        booked_ranges = []
        for appt in existing:
            start = self._time_to_minutes(appt.scheduled_time)
            end = start + appt.duration_minutes + cfg.BUFFER_BETWEEN_APPOINTMENTS_MINUTES
            booked_ranges.append((start, end))

        available = []
        slot_start = cfg.WORKING_HOURS_START * 60
        slot_end_limit = cfg.WORKING_HOURS_END * 60

        while slot_start + cfg.APPOINTMENT_SLOT_MINUTES <= slot_end_limit:
            slot_end = slot_start + cfg.APPOINTMENT_SLOT_MINUTES
            conflict = False
            for booked_start, booked_end in booked_ranges:
                if slot_start < booked_end and slot_end > booked_start:
                    conflict = True
                    break

            if not conflict:
                hours = slot_start // 60
                minutes = slot_start % 60
                available.append(f"{hours:02d}:{minutes:02d}")

            slot_start += cfg.APPOINTMENT_SLOT_MINUTES

        return available

    def get_doctor_schedule(self, doctor_id: str, date: str) -> dict:
        """Get a doctor's full schedule for a given date."""
        appointments = self.db.query(Appointment).filter(
            Appointment.doctor_id == doctor_id,
            Appointment.scheduled_date == date,
            Appointment.status.in_(["scheduled", "confirmed", "in_progress"]),
        ).order_by(Appointment.scheduled_time).all()

        available_slots = self.get_available_slots(doctor_id, date)

        return {
            "doctor_id": doctor_id,
            "date": date,
            "appointments": [a.to_dict() for a in appointments],
            "available_slots": available_slots,
            "total_booked": len(appointments),
            "total_available": len(available_slots),
        }

    @staticmethod
    def _time_to_minutes(time_str: str) -> int:
        """Convert HH:MM to minutes since midnight."""
        parts = time_str.split(":")
        return int(parts[0]) * 60 + int(parts[1])

    def get_stats(self) -> dict:
        """Get appointment statistics."""
        total = self.db.query(Appointment).count()
        scheduled = self.db.query(Appointment).filter(
            Appointment.status == "scheduled"
        ).count()
        completed = self.db.query(Appointment).filter(
            Appointment.status == "completed"
        ).count()
        cancelled = self.db.query(Appointment).filter(
            Appointment.status == "cancelled"
        ).count()

        return {
            "total": total,
            "scheduled": scheduled,
            "completed": completed,
            "cancelled": cancelled,
            "completion_rate": round(completed / total * 100, 1) if total else 0,
        }
