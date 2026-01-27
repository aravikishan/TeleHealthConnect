"""Application configuration for TeleHealthConnect."""

import os

# Server
HOST = "0.0.0.0"
PORT = int(os.environ.get("TELEHEALTH_PORT", 8012))
DEBUG = os.environ.get("TELEHEALTH_DEBUG", "false").lower() == "true"

# Database
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "instance", "telehealthconnect.db")
SQLALCHEMY_DATABASE_URI = os.environ.get(
    "DATABASE_URL", f"sqlite:///{DATABASE_PATH}"
)

# Application
APP_NAME = "TeleHealthConnect"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Telemedicine Platform for Virtual Healthcare Delivery"

# Testing flag
TESTING = False

# Appointment settings
APPOINTMENT_SLOT_MINUTES = 30
WORKING_HOURS_START = 8   # 8 AM
WORKING_HOURS_END = 18    # 6 PM
MAX_APPOINTMENTS_PER_DAY = 20
BUFFER_BETWEEN_APPOINTMENTS_MINUTES = 5

# Consultation settings
MAX_CONSULTATION_DURATION_MINUTES = 60
DEFAULT_CONSULTATION_DURATION_MINUTES = 30
CONSULTATION_STATUSES = [
    "scheduled", "waiting", "in_progress", "completed", "cancelled", "no_show"
]

# Vital signs normal ranges
VITAL_RANGES = {
    "systolic_bp": {"min": 90, "max": 140, "unit": "mmHg", "label": "Systolic BP"},
    "diastolic_bp": {"min": 60, "max": 90, "unit": "mmHg", "label": "Diastolic BP"},
    "heart_rate": {"min": 60, "max": 100, "unit": "bpm", "label": "Heart Rate"},
    "temperature": {"min": 36.1, "max": 37.2, "unit": "C", "label": "Temperature"},
    "spo2": {"min": 95, "max": 100, "unit": "%", "label": "SpO2"},
    "weight": {"min": 30, "max": 200, "unit": "kg", "label": "Weight"},
    "respiratory_rate": {"min": 12, "max": 20, "unit": "breaths/min", "label": "Respiratory Rate"},
}

# Medical specializations
SPECIALIZATIONS = [
    "General Practice",
    "Internal Medicine",
    "Pediatrics",
    "Dermatology",
    "Cardiology",
    "Orthopedics",
    "Neurology",
    "Psychiatry",
    "Ophthalmology",
    "ENT (Otolaryngology)",
    "Gynecology",
    "Urology",
    "Endocrinology",
    "Gastroenterology",
    "Pulmonology",
]

# HIPAA-awareness settings
AUDIT_LOG_ENABLED = True
SESSION_TIMEOUT_MINUTES = 30
REQUIRE_MFA = False  # Placeholder for production
DATA_ENCRYPTION_AT_REST = False  # Placeholder for production
