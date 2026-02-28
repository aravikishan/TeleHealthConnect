# TeleHealthConnect

**A full-stack telemedicine platform for virtual healthcare delivery.**

TeleHealthConnect is a production-ready telemedicine application built with
a React-style single-page application frontend and a FastAPI REST backend.
It demonstrates modern healthcare IT architecture including patient
management, appointment scheduling with conflict detection, video
consultation session management, prescription generation, and vital signs
monitoring.

---

## Architecture Overview

```
+-------------------------------------------------------+
|                    Client Browser                       |
|  +--------------------------------------------------+ |
|  |          React-style SPA (Vanilla JS)             | |
|  |  - Hash-based routing (#/patients, #/doctors)     | |
|  |  - Component rendering (renderDashboard, etc.)    | |
|  |  - State management (AppState)                    | |
|  |  - Fetch API client                               | |
|  +--------------------------------------------------+ |
+--------------------------+----------------------------+
                           | HTTP / REST
+--------------------------v----------------------------+
|                     FastAPI Backend                     |
|  +--------------------------------------------------+ |
|  |  routes/api.py    - REST API endpoints            | |
|  |  routes/views.py  - SPA static file serving       | |
|  +--------------------------------------------------+ |
|  +--------------------------------------------------+ |
|  |  services/appointment.py  - Scheduling logic      | |
|  |  services/consultation.py - Session management    | |
|  +--------------------------------------------------+ |
|  +--------------------------------------------------+ |
|  |  models/schemas.py - SQLAlchemy ORM models        | |
|  |  models/database.py - Engine & session setup      | |
|  +--------------------------------------------------+ |
+--------------------------+----------------------------+
                           |
              +------------v------------+
              |   SQLite Database       |
              |   (instance/*.db)       |
              +-------------------------+
```

## Tech Stack

| Layer       | Technology                                      |
|-------------|------------------------------------------------ |
| Frontend    | React-style SPA (vanilla JS with hash routing)  |
| Backend     | FastAPI (Python 3.10+)                           |
| Database    | SQLite via SQLAlchemy ORM                        |
| API         | RESTful JSON endpoints                           |
| Deployment  | Docker, docker-compose, uvicorn                  |
| Testing     | pytest with coverage                             |
| CI/CD       | GitHub Actions                                   |

## Features

### Patient Management
- Patient registration with demographics, contact info, insurance
- Profile management with medical history and allergy tracking
- Patient search by name or email
- Soft-delete (deactivation) support

### Doctor Profiles
- Doctor registration with specializations
- License verification tracking
- Availability status management
- Consultation fee and rating display
- Filter doctors by specialization

### Appointment Scheduling
- Book appointments with date/time selection
- **Conflict detection**: prevents double-booking doctors
- Working hours enforcement (8 AM - 6 PM)
- Buffer time between appointments (5-minute gap)
- Available slot generation for any doctor/date
- Appointment status management (scheduled, confirmed, in_progress, completed, cancelled, no_show)
- Cancellation with reason tracking

### Consultation Sessions
- Start consultations from appointments or ad-hoc
- Clinical notes with structured fields:
  - Chief complaint
  - Symptoms
  - Diagnosis with ICD-10 code support
  - Treatment plan
  - Follow-up scheduling
- Video consultation flag
- Session timing (start/end timestamps)
- Automatic appointment status update on completion

### Prescription Management
- Generate prescriptions linked to consultations
- Structured medication data:
  - Medication name, dosage, frequency
  - Route of administration
  - Duration and quantity
  - Refill count
  - Special instructions
- Active/inactive prescription status

### Vital Signs Monitoring
- Record vital signs: blood pressure (systolic/diastolic), heart rate,
  temperature, SpO2, weight, respiratory rate
- **Automatic alert generation** for out-of-range values
- Normal range reference data
- Vitals history per patient
- Trend tracking support

### Dashboard
- Real-time statistics: patients, doctors, appointments, consultations
- Upcoming appointment count
- Active consultation tracking
- Recent consultation feed
- Appointment completion rate
- Quick action buttons

## HIPAA Awareness

This application is designed with HIPAA compliance considerations:

- **Audit logging**: Configuration for tracking data access (audit log enabled flag)
- **Session management**: Configurable session timeout (30 minutes default)
- **MFA readiness**: Configuration placeholder for multi-factor authentication
- **Data encryption**: Configuration flags for encryption at rest
- **Minimum necessary**: API endpoints return only required data fields
- **Access controls**: Role-based architecture (patient, doctor, admin)

> **Note**: This is a demonstration platform. Production deployment would
> require additional HIPAA compliance measures including:
> - End-to-end encryption for video consultations
> - BAA (Business Associate Agreement) with cloud providers
> - PHI (Protected Health Information) encryption at rest and in transit
> - Comprehensive audit trail with tamper-proof logging
> - Role-based access control (RBAC) with fine-grained permissions
> - Regular security assessments and penetration testing

## Telemedicine Workflow

```
1. Patient Registration
   |
2. Doctor Selection (by specialization)
   |
3. Appointment Booking
   |--- Conflict Detection
   |--- Working Hours Validation
   |--- Available Slot Check
   |
4. Pre-Consultation
   |--- Vital Signs Recording
   |--- Chief Complaint Entry
   |
5. Video Consultation
   |--- Clinical Notes
   |--- Symptom Documentation
   |--- Diagnosis
   |
6. Post-Consultation
   |--- Prescription Generation
   |--- Treatment Plan
   |--- Follow-up Scheduling
   |
7. Ongoing Care
   |--- Vital Signs Monitoring
   |--- Prescription Tracking
   |--- Follow-up Appointments
```

## API Endpoints

### Dashboard
| Method | Endpoint               | Description                    |
|--------|------------------------|--------------------------------|
| GET    | /api/dashboard         | Dashboard statistics           |
| GET    | /api/health            | Health check                   |

### Patients
| Method | Endpoint               | Description                    |
|--------|------------------------|--------------------------------|
| GET    | /api/patients          | List patients (with search)    |
| GET    | /api/patients/:id      | Get patient details            |
| POST   | /api/patients          | Register new patient           |
| PUT    | /api/patients/:id      | Update patient profile         |
| DELETE | /api/patients/:id      | Deactivate patient             |

### Doctors
| Method | Endpoint                     | Description                 |
|--------|------------------------------|-----------------------------|
| GET    | /api/doctors                 | List doctors (filter by spec)|
| GET    | /api/doctors/:id             | Get doctor details           |
| POST   | /api/doctors                 | Register new doctor          |
| GET    | /api/doctors/:id/schedule    | Get doctor schedule          |
| GET    | /api/doctors/:id/slots       | Get available time slots     |

### Appointments
| Method | Endpoint                          | Description              |
|--------|-----------------------------------|--------------------------|
| GET    | /api/appointments                 | List appointments        |
| GET    | /api/appointments/:id             | Get appointment details  |
| POST   | /api/appointments                 | Book new appointment     |
| PUT    | /api/appointments/:id/cancel      | Cancel appointment       |
| PUT    | /api/appointments/:id/status      | Update status            |

### Consultations
| Method | Endpoint                                  | Description           |
|--------|-------------------------------------------|-----------------------|
| GET    | /api/consultations                        | List consultations    |
| GET    | /api/consultations/:id                    | Get with prescriptions|
| POST   | /api/consultations                        | Start consultation    |
| PUT    | /api/consultations/:id/notes              | Update clinical notes |
| PUT    | /api/consultations/:id/end                | End consultation      |
| POST   | /api/consultations/:id/prescriptions      | Add prescription      |

### Prescriptions & Vitals
| Method | Endpoint               | Description                    |
|--------|------------------------|--------------------------------|
| GET    | /api/prescriptions     | List prescriptions             |
| POST   | /api/vitals            | Record vital signs             |
| GET    | /api/vitals/:id        | Get patient vitals history     |

### Reference Data
| Method | Endpoint               | Description                    |
|--------|------------------------|--------------------------------|
| GET    | /api/specializations   | List medical specializations   |

## Data Models

```
Patient
  - id, first_name, last_name, email, phone
  - date_of_birth, gender, blood_type
  - address, emergency_contact, insurance_id
  - allergies, medical_history
  - is_active, created_at, updated_at

Doctor
  - id, first_name, last_name, email, phone
  - specialization, license_number
  - years_of_experience, bio
  - consultation_fee, rating, total_consultations
  - is_available, is_active, created_at

Appointment
  - id, patient_id, doctor_id
  - scheduled_date, scheduled_time, duration_minutes
  - appointment_type, status, reason, notes
  - is_video, created_at

Consultation
  - id, appointment_id, patient_id, doctor_id
  - status, started_at, ended_at
  - chief_complaint, symptoms, diagnosis
  - diagnosis_code, treatment_plan, clinical_notes
  - follow_up_date, is_video, created_at

Prescription
  - id, consultation_id, patient_id, doctor_id
  - medication_name, dosage, frequency
  - duration, route, instructions
  - quantity, refills, is_active

VitalRecord
  - id, patient_id, recorded_by
  - systolic_bp, diastolic_bp, heart_rate
  - temperature, spo2, weight, respiratory_rate
  - notes, recorded_at
```

## Getting Started

### Prerequisites
- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/telehealthconnect.git
cd telehealthconnect

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the application
bash start.sh
```

The application will be available at `http://localhost:8012`

### Using Docker

```bash
# Build and run with Docker Compose
docker-compose up --build

# Or build manually
docker build -t telehealthconnect .
docker run -p 8012:8012 telehealthconnect
```

### Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=. --cov-report=html

# Run specific test file
pytest tests/test_services.py -v
```

## Frontend Architecture

The frontend follows a React-inspired architecture using vanilla JavaScript:

- **Hash-based Router**: Client-side routing with `#/patients`, `#/doctors`, etc.
- **Component Functions**: `renderDashboard()`, `renderPatients()`, `renderDoctors()`
- **State Management**: Centralized `AppState` object with data caching
- **API Client**: Abstracted `API` object with methods for each endpoint
- **Modal System**: Dynamic modal creation for forms
- **Toast Notifications**: Non-blocking feedback messages
- **Responsive Design**: Mobile-first CSS with sidebar navigation

## Project Structure

```
telehealthconnect/
+-- app.py                          # FastAPI entry point
+-- config.py                       # Application configuration
+-- requirements.txt                # Python dependencies
+-- README.md                       # Documentation
+-- Dockerfile                      # Container image
+-- docker-compose.yml              # Container orchestration
+-- start.sh                        # Start script
+-- LICENSE                         # MIT License
+-- .gitignore                      # Git ignore rules
+-- .github/workflows/ci.yml        # CI pipeline
+-- models/
|   +-- __init__.py
|   +-- database.py                 # SQLAlchemy engine setup
|   +-- schemas.py                  # ORM models
+-- routes/
|   +-- __init__.py
|   +-- api.py                      # REST API endpoints
|   +-- views.py                    # SPA serving
+-- services/
|   +-- __init__.py
|   +-- appointment.py              # Scheduling & conflicts
|   +-- consultation.py             # Session management
+-- frontend/
|   +-- index.html                  # SPA shell
|   +-- static/
|       +-- css/app.css             # Healthcare UI theme
|       +-- js/app.js               # SPA application
+-- tests/
|   +-- conftest.py                 # Test fixtures
|   +-- test_api.py                 # API tests
|   +-- test_models.py              # Model tests
|   +-- test_services.py            # Service tests
+-- seed_data/
    +-- data.json                   # Sample data
```

## Deployment

### VM Deployment

```bash
# SSH into VM
ssh user@your-vm

# Clone and start
git clone https://github.com/yourusername/telehealthconnect.git
cd telehealthconnect
pip install -r requirements.txt
nohup uvicorn app:app --host 0.0.0.0 --port 8012 &
```

### Environment Variables

| Variable           | Default            | Description               |
|--------------------|--------------------|---------------------------|
| TELEHEALTH_PORT    | 8012             | Server port               |
| TELEHEALTH_DEBUG   | false              | Debug mode                |
| DATABASE_URL       | sqlite:///...      | Database connection string|

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file.

---

*Built as a showcase of telemedicine platform architecture, demonstrating
React-style SPA patterns, healthcare data modeling, appointment scheduling
with conflict detection, and HIPAA-aware design principles.*
