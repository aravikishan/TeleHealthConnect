/**
 * TeleHealthConnect -- React-style SPA
 *
 * Single-page application with hash-based routing, component-like
 * rendering functions, fetch API calls, and state management.
 * Implements a complete telemedicine dashboard experience.
 */

/* ==========================================================
   STATE MANAGEMENT
   ========================================================== */

const AppState = {
    currentView: 'dashboard',
    patients: [],
    doctors: [],
    appointments: [],
    consultations: [],
    dashboardStats: null,
    specializations: [],
    loading: false,
    error: null,
    cache: {},
    modals: {
        patientForm: false,
        appointmentForm: false,
        consultationForm: false,
        vitalsForm: false,
        prescriptionForm: false,
    },
    selectedPatient: null,
    selectedDoctor: null,
    selectedAppointment: null,
    selectedConsultation: null,
};

/* ==========================================================
   API CLIENT
   ========================================================== */

const API = {
    baseUrl: '/api',

    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const config = {
            headers: { 'Content-Type': 'application/json' },
            ...options,
        };
        try {
            const response = await fetch(url, config);
            if (!response.ok) {
                const errData = await response.json().catch(() => ({}));
                throw new Error(errData.detail || `HTTP ${response.status}`);
            }
            return await response.json();
        } catch (err) {
            console.error(`API Error [${endpoint}]:`, err);
            throw err;
        }
    },

    // Dashboard
    getDashboard() { return this.request('/dashboard'); },

    // Patients
    getPatients(search = '') {
        const q = search ? `?search=${encodeURIComponent(search)}` : '';
        return this.request(`/patients${q}`);
    },
    getPatient(id) { return this.request(`/patients/${id}`); },
    createPatient(data) {
        return this.request('/patients', { method: 'POST', body: JSON.stringify(data) });
    },
    updatePatient(id, data) {
        return this.request(`/patients/${id}`, { method: 'PUT', body: JSON.stringify(data) });
    },

    // Doctors
    getDoctors(specialization = '') {
        const q = specialization ? `?specialization=${encodeURIComponent(specialization)}` : '';
        return this.request(`/doctors${q}`);
    },
    getDoctor(id) { return this.request(`/doctors/${id}`); },
    createDoctor(data) {
        return this.request('/doctors', { method: 'POST', body: JSON.stringify(data) });
    },
    getDoctorSlots(doctorId, date) {
        return this.request(`/doctors/${doctorId}/slots?date=${date}`);
    },

    // Appointments
    getAppointments(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        return this.request(`/appointments${params ? '?' + params : ''}`);
    },
    getAppointment(id) { return this.request(`/appointments/${id}`); },
    createAppointment(data) {
        return this.request('/appointments', { method: 'POST', body: JSON.stringify(data) });
    },
    cancelAppointment(id, reason = '') {
        return this.request(`/appointments/${id}/cancel?reason=${encodeURIComponent(reason)}`, { method: 'PUT' });
    },

    // Consultations
    getConsultations(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        return this.request(`/consultations${params ? '?' + params : ''}`);
    },
    getConsultation(id) { return this.request(`/consultations/${id}`); },
    startConsultation(data) {
        return this.request('/consultations', { method: 'POST', body: JSON.stringify(data) });
    },
    updateNotes(id, data) {
        return this.request(`/consultations/${id}/notes`, { method: 'PUT', body: JSON.stringify(data) });
    },
    endConsultation(id, data) {
        return this.request(`/consultations/${id}/end`, { method: 'PUT', body: JSON.stringify(data) });
    },

    // Prescriptions
    addPrescription(consultationId, data) {
        return this.request(`/consultations/${consultationId}/prescriptions`, { method: 'POST', body: JSON.stringify(data) });
    },
    getPrescriptions(filters = {}) {
        const params = new URLSearchParams(filters).toString();
        return this.request(`/prescriptions${params ? '?' + params : ''}`);
    },

    // Vitals
    recordVitals(data) {
        return this.request('/vitals', { method: 'POST', body: JSON.stringify(data) });
    },
    getPatientVitals(patientId) {
        return this.request(`/vitals/${patientId}`);
    },

    // Specializations
    getSpecializations() { return this.request('/specializations'); },
};

/* ==========================================================
   ROUTER
   ========================================================== */

const Router = {
    routes: {
        '': 'dashboard',
        'dashboard': 'dashboard',
        'patients': 'patients',
        'doctors': 'doctors',
        'appointments': 'appointments',
        'consultations': 'consultations',
        'vitals': 'vitals',
        'prescriptions': 'prescriptions',
    },

    init() {
        window.addEventListener('hashchange', () => this.handleRoute());
        this.handleRoute();
    },

    navigate(path) {
        window.location.hash = `#/${path}`;
    },

    handleRoute() {
        const hash = window.location.hash.slice(2) || '';
        const route = hash.split('/')[0] || 'dashboard';
        const param = hash.split('/')[1] || null;

        const view = this.routes[route] || 'dashboard';
        AppState.currentView = view;

        updateSidebarActive(view);
        renderCurrentView(view, param);
    },
};

/* ==========================================================
   TOAST NOTIFICATIONS
   ========================================================== */

function showToast(message, type = 'info') {
    let container = document.querySelector('.toast-container');
    if (!container) {
        container = document.createElement('div');
        container.className = 'toast-container';
        document.body.appendChild(container);
    }
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

/* ==========================================================
   UTILITY FUNCTIONS
   ========================================================== */

function formatDate(dateStr) {
    if (!dateStr) return 'N/A';
    try {
        const d = new Date(dateStr);
        return d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
    } catch { return dateStr; }
}

function formatDateTime(dateStr) {
    if (!dateStr) return 'N/A';
    try {
        const d = new Date(dateStr);
        return d.toLocaleString('en-US', {
            year: 'numeric', month: 'short', day: 'numeric',
            hour: '2-digit', minute: '2-digit',
        });
    } catch { return dateStr; }
}

function statusBadge(status) {
    const s = (status || 'unknown').replace(/_/g, '-');
    return `<span class="badge badge-${s}">${status || 'unknown'}</span>`;
}

function escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

/* ==========================================================
   SIDEBAR MANAGEMENT
   ========================================================== */

function updateSidebarActive(view) {
    document.querySelectorAll('.nav-item').forEach(item => {
        item.classList.toggle('active', item.dataset.view === view);
    });
}

/* ==========================================================
   MAIN RENDER FUNCTION
   ========================================================== */

async function renderCurrentView(view, param) {
    const content = document.querySelector('.page-content');
    if (!content) return;

    content.innerHTML = '<div class="loading-screen"><div class="loading-spinner"></div><p>Loading...</p></div>';

    try {
        switch (view) {
            case 'dashboard': await renderDashboard(content); break;
            case 'patients': await renderPatients(content, param); break;
            case 'doctors': await renderDoctors(content, param); break;
            case 'appointments': await renderAppointments(content, param); break;
            case 'consultations': await renderConsultations(content, param); break;
            case 'vitals': await renderVitals(content); break;
            case 'prescriptions': await renderPrescriptions(content); break;
            default: await renderDashboard(content);
        }
    } catch (err) {
        content.innerHTML = `
            <div class="empty-state">
                <div class="empty-icon">&#x26A0;</div>
                <p>Error loading page: ${escapeHtml(err.message)}</p>
                <button class="btn btn-primary" onclick="Router.navigate('dashboard')">Go to Dashboard</button>
            </div>`;
    }
}

/* ==========================================================
   DASHBOARD
   ========================================================== */

async function renderDashboard(container) {
    let stats;
    try {
        stats = await API.getDashboard();
        AppState.dashboardStats = stats;
    } catch {
        stats = { total_patients: 0, total_doctors: 0, total_appointments: 0,
                  total_consultations: 0, upcoming_appointments: 0,
                  completed_consultations: 0, total_prescriptions: 0,
                  total_vitals: 0, active_consultations: 0,
                  recent_consultations: [], appointment_stats: {} };
    }

    const apptStats = stats.appointment_stats || {};

    container.innerHTML = `
        <h2 style="margin-bottom: 1.5rem; color: var(--text-primary);">Dashboard</h2>

        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-icon patients">&#x1F464;</div>
                <div class="stat-info">
                    <div class="stat-label">Total Patients</div>
                    <div class="stat-value">${stats.total_patients}</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon doctors">&#x1F9D1;</div>
                <div class="stat-info">
                    <div class="stat-label">Doctors</div>
                    <div class="stat-value">${stats.total_doctors}</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon appointments">&#x1F4C5;</div>
                <div class="stat-info">
                    <div class="stat-label">Appointments</div>
                    <div class="stat-value">${stats.total_appointments}</div>
                    <div class="stat-change positive">${stats.upcoming_appointments} upcoming</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon consultations">&#x1F4AC;</div>
                <div class="stat-info">
                    <div class="stat-label">Consultations</div>
                    <div class="stat-value">${stats.total_consultations}</div>
                    <div class="stat-change positive">${stats.active_consultations} active</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon prescriptions">&#x1F48A;</div>
                <div class="stat-info">
                    <div class="stat-label">Prescriptions</div>
                    <div class="stat-value">${stats.total_prescriptions}</div>
                </div>
            </div>
            <div class="stat-card">
                <div class="stat-icon vitals">&#x2764;</div>
                <div class="stat-info">
                    <div class="stat-label">Vital Records</div>
                    <div class="stat-value">${stats.total_vitals}</div>
                </div>
            </div>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem;">
            <div class="card">
                <div class="card-header">
                    <h3>Recent Consultations</h3>
                    <button class="btn btn-sm btn-secondary" onclick="Router.navigate('consultations')">View All</button>
                </div>
                <div class="card-body" style="padding: 0;">
                    <table class="data-table">
                        <thead>
                            <tr>
                                <th>Patient</th>
                                <th>Doctor</th>
                                <th>Status</th>
                                <th>Date</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${stats.recent_consultations.length ? stats.recent_consultations.map(c => `
                                <tr>
                                    <td>${escapeHtml(c.patient_name || 'N/A')}</td>
                                    <td>${escapeHtml(c.doctor_name || 'N/A')}</td>
                                    <td>${statusBadge(c.status)}</td>
                                    <td>${formatDate(c.created_at)}</td>
                                </tr>
                            `).join('') : '<tr class="empty-row"><td colspan="4">No consultations yet</td></tr>'}
                        </tbody>
                    </table>
                </div>
            </div>

            <div class="card">
                <div class="card-header">
                    <h3>Appointment Overview</h3>
                    <button class="btn btn-sm btn-secondary" onclick="Router.navigate('appointments')">View All</button>
                </div>
                <div class="card-body">
                    <div class="stats-grid" style="margin-bottom: 0;">
                        <div style="text-align: center; padding: 1rem;">
                            <div style="font-size: 2rem; font-weight: 700; color: var(--primary);">${apptStats.scheduled || 0}</div>
                            <div style="font-size: 0.8rem; color: var(--text-secondary);">Scheduled</div>
                        </div>
                        <div style="text-align: center; padding: 1rem;">
                            <div style="font-size: 2rem; font-weight: 700; color: var(--success);">${apptStats.completed || 0}</div>
                            <div style="font-size: 0.8rem; color: var(--text-secondary);">Completed</div>
                        </div>
                        <div style="text-align: center; padding: 1rem;">
                            <div style="font-size: 2rem; font-weight: 700; color: var(--danger);">${apptStats.cancelled || 0}</div>
                            <div style="font-size: 0.8rem; color: var(--text-secondary);">Cancelled</div>
                        </div>
                        <div style="text-align: center; padding: 1rem;">
                            <div style="font-size: 2rem; font-weight: 700; color: var(--teal);">${apptStats.completion_rate || 0}%</div>
                            <div style="font-size: 0.8rem; color: var(--text-secondary);">Completion Rate</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <div class="card" style="margin-top: 1.5rem;">
            <div class="card-header">
                <h3>Quick Actions</h3>
            </div>
            <div class="card-body" style="display: flex; gap: 1rem; flex-wrap: wrap;">
                <button class="btn btn-primary" onclick="showPatientModal()">+ New Patient</button>
                <button class="btn btn-teal" onclick="Router.navigate('appointments')">Book Appointment</button>
                <button class="btn btn-success" onclick="Router.navigate('consultations')">Start Consultation</button>
                <button class="btn btn-secondary" onclick="Router.navigate('vitals')">Record Vitals</button>
            </div>
        </div>
    `;
}

/* ==========================================================
   PATIENTS
   ========================================================== */

async function renderPatients(container, patientId) {
    if (patientId) {
        return renderPatientDetail(container, patientId);
    }

    let data;
    try {
        data = await API.getPatients();
        AppState.patients = data.patients || [];
    } catch {
        AppState.patients = [];
    }

    container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem;">
            <h2>Patients</h2>
            <button class="btn btn-primary" onclick="showPatientModal()">+ Register Patient</button>
        </div>

        <div class="card" style="margin-bottom: 1rem;">
            <div class="card-body" style="padding: 0.75rem 1rem;">
                <input type="text" class="form-control" placeholder="Search patients by name or email..."
                       id="patientSearch" onkeyup="handlePatientSearch(this.value)">
            </div>
        </div>

        <div class="card">
            <div class="card-body" style="padding: 0;">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Name</th>
                            <th>Email</th>
                            <th>Phone</th>
                            <th>DOB</th>
                            <th>Gender</th>
                            <th>Blood Type</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody id="patientsTableBody">
                        ${renderPatientRows(AppState.patients)}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderPatientRows(patients) {
    if (!patients.length) {
        return '<tr class="empty-row"><td colspan="7">No patients found. Register your first patient above.</td></tr>';
    }
    return patients.map(p => `
        <tr>
            <td><a href="#/patients/${p.id}" style="font-weight: 600;">${escapeHtml(p.full_name)}</a></td>
            <td>${escapeHtml(p.email)}</td>
            <td>${escapeHtml(p.phone || '-')}</td>
            <td>${p.date_of_birth || '-'}</td>
            <td>${escapeHtml(p.gender || '-')}</td>
            <td>${escapeHtml(p.blood_type || '-')}</td>
            <td>
                <button class="btn btn-sm btn-secondary" onclick="Router.navigate('patients/${p.id}')">View</button>
            </td>
        </tr>
    `).join('');
}

let searchTimeout;
async function handlePatientSearch(query) {
    clearTimeout(searchTimeout);
    searchTimeout = setTimeout(async () => {
        try {
            const data = await API.getPatients(query);
            AppState.patients = data.patients || [];
            const tbody = document.getElementById('patientsTableBody');
            if (tbody) tbody.innerHTML = renderPatientRows(AppState.patients);
        } catch (err) {
            showToast('Search failed: ' + err.message, 'error');
        }
    }, 300);
}

async function renderPatientDetail(container, patientId) {
    let patient, vitals;
    try {
        patient = await API.getPatient(patientId);
        const vitalsData = await API.getPatientVitals(patientId);
        vitals = vitalsData.vitals || [];
    } catch (err) {
        container.innerHTML = `<div class="empty-state"><p>Patient not found</p>
            <button class="btn btn-primary" onclick="Router.navigate('patients')">Back to Patients</button></div>`;
        return;
    }

    container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem;">
            <div>
                <button class="btn btn-sm btn-secondary" onclick="Router.navigate('patients')" style="margin-bottom: 0.5rem;">Back to Patients</button>
                <h2>${escapeHtml(patient.full_name)}</h2>
            </div>
            <div style="display: flex; gap: 0.5rem;">
                <button class="btn btn-teal" onclick="showVitalsModal('${patient.id}')">Record Vitals</button>
                <button class="btn btn-primary" onclick="showAppointmentModalForPatient('${patient.id}')">Book Appointment</button>
            </div>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem;">
            <div class="card">
                <div class="card-header"><h3>Patient Information</h3></div>
                <div class="card-body">
                    <div class="detail-grid">
                        <div class="detail-item">
                            <div class="detail-label">Email</div>
                            <div class="detail-value">${escapeHtml(patient.email)}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Phone</div>
                            <div class="detail-value">${escapeHtml(patient.phone || 'N/A')}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Date of Birth</div>
                            <div class="detail-value">${patient.date_of_birth || 'N/A'}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Gender</div>
                            <div class="detail-value">${escapeHtml(patient.gender || 'N/A')}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Blood Type</div>
                            <div class="detail-value">${escapeHtml(patient.blood_type || 'N/A')}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Insurance ID</div>
                            <div class="detail-value">${escapeHtml(patient.insurance_id || 'N/A')}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Emergency Contact</div>
                            <div class="detail-value">${escapeHtml(patient.emergency_contact || 'N/A')}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Allergies</div>
                            <div class="detail-value">${escapeHtml(patient.allergies || 'None reported')}</div>
                        </div>
                    </div>
                </div>
            </div>

            <div class="card">
                <div class="card-header"><h3>Recent Vital Signs</h3></div>
                <div class="card-body">
                    ${vitals.length ? renderVitalsSummary(vitals[0]) : '<div class="empty-state"><p>No vitals recorded</p></div>'}
                </div>
            </div>
        </div>

        <div class="card" style="margin-top: 1.5rem;">
            <div class="card-header"><h3>Vitals History</h3></div>
            <div class="card-body" style="padding: 0;">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>BP (mmHg)</th>
                            <th>Heart Rate</th>
                            <th>Temp (C)</th>
                            <th>SpO2 (%)</th>
                            <th>Weight (kg)</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${vitals.length ? vitals.map(v => `
                            <tr>
                                <td>${formatDateTime(v.recorded_at)}</td>
                                <td>${v.systolic_bp || '-'}/${v.diastolic_bp || '-'}</td>
                                <td>${v.heart_rate || '-'}</td>
                                <td>${v.temperature || '-'}</td>
                                <td>${v.spo2 || '-'}</td>
                                <td>${v.weight || '-'}</td>
                            </tr>
                        `).join('') : '<tr class="empty-row"><td colspan="6">No vitals recorded yet</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderVitalsSummary(vital) {
    return `
        <div class="vitals-grid">
            <div class="vital-item">
                <div class="vital-value">${vital.systolic_bp || '-'}/${vital.diastolic_bp || '-'}</div>
                <div class="vital-label">Blood Pressure</div>
                <div class="vital-unit">mmHg</div>
            </div>
            <div class="vital-item">
                <div class="vital-value">${vital.heart_rate || '-'}</div>
                <div class="vital-label">Heart Rate</div>
                <div class="vital-unit">bpm</div>
            </div>
            <div class="vital-item">
                <div class="vital-value">${vital.temperature || '-'}</div>
                <div class="vital-label">Temperature</div>
                <div class="vital-unit">&deg;C</div>
            </div>
            <div class="vital-item">
                <div class="vital-value">${vital.spo2 || '-'}</div>
                <div class="vital-label">SpO2</div>
                <div class="vital-unit">%</div>
            </div>
            <div class="vital-item">
                <div class="vital-value">${vital.weight || '-'}</div>
                <div class="vital-label">Weight</div>
                <div class="vital-unit">kg</div>
            </div>
            <div class="vital-item">
                <div class="vital-value">${vital.respiratory_rate || '-'}</div>
                <div class="vital-label">Resp. Rate</div>
                <div class="vital-unit">breaths/min</div>
            </div>
        </div>
        <p style="font-size: 0.8rem; color: var(--text-light); margin-top: 0.75rem;">
            Recorded: ${formatDateTime(vital.recorded_at)}
        </p>
    `;
}

/* ==========================================================
   DOCTORS
   ========================================================== */

async function renderDoctors(container, doctorId) {
    if (doctorId) {
        return renderDoctorDetail(container, doctorId);
    }

    let data, specs;
    try {
        data = await API.getDoctors();
        specs = await API.getSpecializations();
        AppState.doctors = data.doctors || [];
        AppState.specializations = specs.specializations || [];
    } catch {
        AppState.doctors = [];
        AppState.specializations = [];
    }

    container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem;">
            <h2>Doctors</h2>
            <button class="btn btn-primary" onclick="showDoctorModal()">+ Add Doctor</button>
        </div>

        <div class="card" style="margin-bottom: 1rem;">
            <div class="card-body" style="padding: 0.75rem 1rem; display: flex; gap: 1rem;">
                <select class="form-control" id="specFilter" onchange="handleSpecFilter(this.value)" style="max-width: 250px;">
                    <option value="">All Specializations</option>
                    ${AppState.specializations.map(s => `<option value="${s}">${s}</option>`).join('')}
                </select>
            </div>
        </div>

        <div style="display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 1.25rem;" id="doctorsGrid">
            ${renderDoctorCards(AppState.doctors)}
        </div>
    `;
}

function renderDoctorCards(doctors) {
    if (!doctors.length) {
        return '<div class="empty-state" style="grid-column: 1 / -1;"><p>No doctors found</p></div>';
    }
    return doctors.map(d => `
        <div class="card" style="cursor: pointer;" onclick="Router.navigate('doctors/${d.id}')">
            <div class="card-body">
                <div style="display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;">
                    <div style="width: 56px; height: 56px; border-radius: var(--radius-full); background: linear-gradient(135deg, var(--primary), var(--teal)); color: white; display: flex; align-items: center; justify-content: center; font-size: 1.25rem; font-weight: 700;">
                        ${d.first_name[0]}${d.last_name[0]}
                    </div>
                    <div>
                        <h4 style="margin: 0; font-size: 1rem;">${escapeHtml(d.full_name)}</h4>
                        <span class="badge badge-confirmed" style="margin-top: 0.25rem;">${escapeHtml(d.specialization)}</span>
                    </div>
                </div>
                <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem; font-size: 0.85rem; color: var(--text-secondary);">
                    <div>Experience: ${d.years_of_experience} yrs</div>
                    <div>Fee: $${d.consultation_fee}</div>
                    <div>Rating: ${d.rating}/5.0</div>
                    <div>Consults: ${d.total_consultations}</div>
                </div>
                <div style="margin-top: 0.75rem;">
                    ${d.is_available ? '<span class="badge badge-completed">Available</span>' : '<span class="badge badge-cancelled">Unavailable</span>'}
                </div>
            </div>
        </div>
    `).join('');
}

async function handleSpecFilter(specialization) {
    try {
        const data = await API.getDoctors(specialization);
        AppState.doctors = data.doctors || [];
        const grid = document.getElementById('doctorsGrid');
        if (grid) grid.innerHTML = renderDoctorCards(AppState.doctors);
    } catch (err) {
        showToast('Filter failed: ' + err.message, 'error');
    }
}

async function renderDoctorDetail(container, doctorId) {
    let doctor;
    try {
        doctor = await API.getDoctor(doctorId);
    } catch {
        container.innerHTML = '<div class="empty-state"><p>Doctor not found</p></div>';
        return;
    }

    container.innerHTML = `
        <div style="margin-bottom: 1.5rem;">
            <button class="btn btn-sm btn-secondary" onclick="Router.navigate('doctors')" style="margin-bottom: 0.5rem;">Back to Doctors</button>
            <h2>${escapeHtml(doctor.full_name)}</h2>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem;">
            <div class="card">
                <div class="card-header"><h3>Doctor Profile</h3></div>
                <div class="card-body">
                    <div class="detail-grid">
                        <div class="detail-item">
                            <div class="detail-label">Specialization</div>
                            <div class="detail-value">${escapeHtml(doctor.specialization)}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">License Number</div>
                            <div class="detail-value">${escapeHtml(doctor.license_number || 'N/A')}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Experience</div>
                            <div class="detail-value">${doctor.years_of_experience} years</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Consultation Fee</div>
                            <div class="detail-value">$${doctor.consultation_fee}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Rating</div>
                            <div class="detail-value">${doctor.rating} / 5.0</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Total Consultations</div>
                            <div class="detail-value">${doctor.total_consultations}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Email</div>
                            <div class="detail-value">${escapeHtml(doctor.email)}</div>
                        </div>
                        <div class="detail-item">
                            <div class="detail-label">Status</div>
                            <div class="detail-value">${doctor.is_available ? '<span class="badge badge-completed">Available</span>' : '<span class="badge badge-cancelled">Unavailable</span>'}</div>
                        </div>
                    </div>
                    ${doctor.bio ? `<div style="margin-top: 1rem;"><div class="detail-label">Bio</div><p style="color: var(--text-secondary); font-size: 0.9rem;">${escapeHtml(doctor.bio)}</p></div>` : ''}
                </div>
            </div>

            <div class="card">
                <div class="card-header"><h3>Quick Actions</h3></div>
                <div class="card-body" style="display: flex; flex-direction: column; gap: 0.75rem;">
                    <button class="btn btn-primary" onclick="showAppointmentModalForDoctor('${doctor.id}')">Book Appointment</button>
                    <button class="btn btn-secondary" onclick="Router.navigate('appointments')">View Appointments</button>
                </div>
            </div>
        </div>
    `;
}

/* ==========================================================
   APPOINTMENTS
   ========================================================== */

async function renderAppointments(container, appointmentId) {
    if (appointmentId) {
        return renderAppointmentDetail(container, appointmentId);
    }

    let data;
    try {
        data = await API.getAppointments();
        AppState.appointments = data.appointments || [];
    } catch {
        AppState.appointments = [];
    }

    container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem;">
            <h2>Appointments</h2>
            <button class="btn btn-primary" onclick="showAppointmentModal()">+ Book Appointment</button>
        </div>

        <div class="card">
            <div class="card-body" style="padding: 0;">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Date & Time</th>
                            <th>Patient</th>
                            <th>Doctor</th>
                            <th>Type</th>
                            <th>Duration</th>
                            <th>Status</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${AppState.appointments.length ? AppState.appointments.map(a => `
                            <tr>
                                <td>${a.scheduled_date} ${a.scheduled_time}</td>
                                <td>${escapeHtml(a.patient_name || a.patient_id)}</td>
                                <td>${escapeHtml(a.doctor_name || a.doctor_id)}</td>
                                <td>${escapeHtml(a.appointment_type)}${a.is_video ? ' <span class="badge badge-video">Video</span>' : ''}</td>
                                <td>${a.duration_minutes} min</td>
                                <td>${statusBadge(a.status)}</td>
                                <td>
                                    <div style="display: flex; gap: 0.25rem;">
                                        ${a.status === 'scheduled' ? `
                                            <button class="btn btn-sm btn-success" onclick="startConsultFromAppt('${a.id}')">Start</button>
                                            <button class="btn btn-sm btn-danger" onclick="cancelAppt('${a.id}')">Cancel</button>
                                        ` : ''}
                                    </div>
                                </td>
                            </tr>
                        `).join('') : '<tr class="empty-row"><td colspan="7">No appointments found. Book one above.</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

async function renderAppointmentDetail(container, appointmentId) {
    let appt;
    try { appt = await API.getAppointment(appointmentId); }
    catch { container.innerHTML = '<div class="empty-state"><p>Appointment not found</p></div>'; return; }

    container.innerHTML = `
        <button class="btn btn-sm btn-secondary" onclick="Router.navigate('appointments')" style="margin-bottom: 1rem;">Back</button>
        <h2>Appointment Details</h2>
        <div class="card" style="margin-top: 1rem;">
            <div class="card-body">
                <div class="detail-grid">
                    <div class="detail-item"><div class="detail-label">Patient</div><div class="detail-value">${escapeHtml(appt.patient_name || appt.patient_id)}</div></div>
                    <div class="detail-item"><div class="detail-label">Doctor</div><div class="detail-value">${escapeHtml(appt.doctor_name || appt.doctor_id)}</div></div>
                    <div class="detail-item"><div class="detail-label">Date</div><div class="detail-value">${appt.scheduled_date}</div></div>
                    <div class="detail-item"><div class="detail-label">Time</div><div class="detail-value">${appt.scheduled_time}</div></div>
                    <div class="detail-item"><div class="detail-label">Type</div><div class="detail-value">${escapeHtml(appt.appointment_type)}</div></div>
                    <div class="detail-item"><div class="detail-label">Status</div><div class="detail-value">${statusBadge(appt.status)}</div></div>
                    <div class="detail-item"><div class="detail-label">Duration</div><div class="detail-value">${appt.duration_minutes} min</div></div>
                    <div class="detail-item"><div class="detail-label">Video</div><div class="detail-value">${appt.is_video ? 'Yes' : 'No'}</div></div>
                </div>
                ${appt.reason ? `<div style="margin-top: 1rem;"><div class="detail-label">Reason</div><p>${escapeHtml(appt.reason)}</p></div>` : ''}
            </div>
        </div>
    `;
}

async function cancelAppt(id) {
    if (!confirm('Cancel this appointment?')) return;
    try {
        await API.cancelAppointment(id);
        showToast('Appointment cancelled', 'success');
        Router.navigate('appointments');
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

async function startConsultFromAppt(appointmentId) {
    try {
        await API.startConsultation({ appointment_id: appointmentId });
        showToast('Consultation started', 'success');
        Router.navigate('consultations');
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

/* ==========================================================
   CONSULTATIONS
   ========================================================== */

async function renderConsultations(container, consultationId) {
    if (consultationId) {
        return renderConsultationDetail(container, consultationId);
    }

    let data;
    try {
        data = await API.getConsultations();
        AppState.consultations = data.consultations || [];
    } catch {
        AppState.consultations = [];
    }

    container.innerHTML = `
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem;">
            <h2>Consultations</h2>
            <button class="btn btn-success" onclick="showConsultationModal()">+ Start Consultation</button>
        </div>

        <div class="card">
            <div class="card-body" style="padding: 0;">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Patient</th>
                            <th>Doctor</th>
                            <th>Chief Complaint</th>
                            <th>Diagnosis</th>
                            <th>Status</th>
                            <th>Date</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${AppState.consultations.length ? AppState.consultations.map(c => `
                            <tr>
                                <td>${escapeHtml(c.patient_name || c.patient_id)}</td>
                                <td>${escapeHtml(c.doctor_name || c.doctor_id)}</td>
                                <td>${escapeHtml((c.chief_complaint || '').substring(0, 40))}${(c.chief_complaint || '').length > 40 ? '...' : ''}</td>
                                <td>${escapeHtml((c.diagnosis || '-').substring(0, 30))}</td>
                                <td>${statusBadge(c.status)}</td>
                                <td>${formatDate(c.created_at)}</td>
                                <td>
                                    <button class="btn btn-sm btn-secondary" onclick="Router.navigate('consultations/${c.id}')">View</button>
                                </td>
                            </tr>
                        `).join('') : '<tr class="empty-row"><td colspan="7">No consultations yet</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

async function renderConsultationDetail(container, consultationId) {
    let consult;
    try { consult = await API.getConsultation(consultationId); }
    catch { container.innerHTML = '<div class="empty-state"><p>Consultation not found</p></div>'; return; }

    const prescriptions = consult.prescriptions || [];

    container.innerHTML = `
        <button class="btn btn-sm btn-secondary" onclick="Router.navigate('consultations')" style="margin-bottom: 1rem;">Back</button>
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
            <h2>Consultation Details</h2>
            <div style="display: flex; gap: 0.5rem;">
                ${consult.status === 'in_progress' ? `
                    <button class="btn btn-teal" onclick="showPrescriptionModal('${consult.id}')">Add Prescription</button>
                    <button class="btn btn-danger" onclick="endConsult('${consult.id}')">End Consultation</button>
                ` : ''}
            </div>
        </div>

        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem;">
            <div class="card">
                <div class="card-header"><h3>Session Info</h3></div>
                <div class="card-body">
                    <div class="detail-grid">
                        <div class="detail-item"><div class="detail-label">Patient</div><div class="detail-value">${escapeHtml(consult.patient_name || 'N/A')}</div></div>
                        <div class="detail-item"><div class="detail-label">Doctor</div><div class="detail-value">${escapeHtml(consult.doctor_name || 'N/A')}</div></div>
                        <div class="detail-item"><div class="detail-label">Status</div><div class="detail-value">${statusBadge(consult.status)}</div></div>
                        <div class="detail-item"><div class="detail-label">Video</div><div class="detail-value">${consult.is_video ? 'Yes' : 'No'}</div></div>
                        <div class="detail-item"><div class="detail-label">Started</div><div class="detail-value">${formatDateTime(consult.started_at)}</div></div>
                        <div class="detail-item"><div class="detail-label">Ended</div><div class="detail-value">${formatDateTime(consult.ended_at)}</div></div>
                    </div>
                </div>
            </div>

            <div class="card">
                <div class="card-header"><h3>Clinical Notes</h3></div>
                <div class="card-body">
                    <div class="detail-item"><div class="detail-label">Chief Complaint</div><div class="detail-value">${escapeHtml(consult.chief_complaint || 'N/A')}</div></div>
                    <div class="detail-item" style="margin-top: 0.75rem;"><div class="detail-label">Symptoms</div><div class="detail-value">${escapeHtml(consult.symptoms || 'N/A')}</div></div>
                    <div class="detail-item" style="margin-top: 0.75rem;"><div class="detail-label">Diagnosis</div><div class="detail-value">${escapeHtml(consult.diagnosis || 'Pending')}</div></div>
                    <div class="detail-item" style="margin-top: 0.75rem;"><div class="detail-label">Treatment Plan</div><div class="detail-value">${escapeHtml(consult.treatment_plan || 'N/A')}</div></div>
                    ${consult.follow_up_date ? `<div class="detail-item" style="margin-top: 0.75rem;"><div class="detail-label">Follow-up</div><div class="detail-value">${consult.follow_up_date}</div></div>` : ''}
                </div>
            </div>
        </div>

        <div class="card" style="margin-top: 1.5rem;">
            <div class="card-header">
                <h3>Prescriptions</h3>
                ${consult.status === 'in_progress' ? `<button class="btn btn-sm btn-primary" onclick="showPrescriptionModal('${consult.id}')">+ Add</button>` : ''}
            </div>
            <div class="card-body" style="padding: 0;">
                <table class="data-table">
                    <thead>
                        <tr><th>Medication</th><th>Dosage</th><th>Frequency</th><th>Duration</th><th>Route</th><th>Instructions</th></tr>
                    </thead>
                    <tbody>
                        ${prescriptions.length ? prescriptions.map(p => `
                            <tr>
                                <td style="font-weight: 600;">${escapeHtml(p.medication_name)}</td>
                                <td>${escapeHtml(p.dosage)}</td>
                                <td>${escapeHtml(p.frequency)}</td>
                                <td>${escapeHtml(p.duration || '-')}</td>
                                <td>${escapeHtml(p.route)}</td>
                                <td>${escapeHtml(p.instructions || '-')}</td>
                            </tr>
                        `).join('') : '<tr class="empty-row"><td colspan="6">No prescriptions added</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

async function endConsult(id) {
    const diagnosis = prompt('Enter diagnosis:');
    if (diagnosis === null) return;
    try {
        await API.endConsultation(id, { diagnosis, treatment_plan: '' });
        showToast('Consultation completed', 'success');
        Router.navigate('consultations/' + id);
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

/* ==========================================================
   VITALS
   ========================================================== */

async function renderVitals(container) {
    let patients;
    try {
        const data = await API.getPatients();
        patients = data.patients || [];
    } catch { patients = []; }

    container.innerHTML = `
        <h2 style="margin-bottom: 1.5rem;">Record Vital Signs</h2>
        <div class="card">
            <div class="card-body">
                <form id="vitalsForm" onsubmit="handleVitalsSubmit(event)">
                    <div class="form-group">
                        <label>Patient</label>
                        <select class="form-control" name="patient_id" required>
                            <option value="">Select patient...</option>
                            ${patients.map(p => `<option value="${p.id}">${escapeHtml(p.full_name)}</option>`).join('')}
                        </select>
                    </div>
                    <div class="form-row-3">
                        <div class="form-group">
                            <label>Systolic BP (mmHg)</label>
                            <input type="number" class="form-control" name="systolic_bp" step="1" placeholder="120">
                        </div>
                        <div class="form-group">
                            <label>Diastolic BP (mmHg)</label>
                            <input type="number" class="form-control" name="diastolic_bp" step="1" placeholder="80">
                        </div>
                        <div class="form-group">
                            <label>Heart Rate (bpm)</label>
                            <input type="number" class="form-control" name="heart_rate" step="1" placeholder="72">
                        </div>
                    </div>
                    <div class="form-row-3">
                        <div class="form-group">
                            <label>Temperature (C)</label>
                            <input type="number" class="form-control" name="temperature" step="0.1" placeholder="36.6">
                        </div>
                        <div class="form-group">
                            <label>SpO2 (%)</label>
                            <input type="number" class="form-control" name="spo2" step="1" placeholder="98">
                        </div>
                        <div class="form-group">
                            <label>Weight (kg)</label>
                            <input type="number" class="form-control" name="weight" step="0.1" placeholder="70">
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Respiratory Rate (breaths/min)</label>
                        <input type="number" class="form-control" name="respiratory_rate" step="1" placeholder="16" style="max-width: 250px;">
                    </div>
                    <div class="form-group">
                        <label>Notes</label>
                        <textarea class="form-control" name="notes" placeholder="Optional notes..."></textarea>
                    </div>
                    <button type="submit" class="btn btn-primary">Record Vitals</button>
                </form>
            </div>
        </div>
    `;
}

async function handleVitalsSubmit(e) {
    e.preventDefault();
    const form = e.target;
    const fd = new FormData(form);
    const data = {};
    for (const [key, val] of fd.entries()) {
        if (val === '') continue;
        data[key] = ['systolic_bp','diastolic_bp','heart_rate','temperature','spo2','weight','respiratory_rate'].includes(key)
            ? parseFloat(val) : val;
    }
    if (!data.patient_id) { showToast('Please select a patient', 'warning'); return; }
    try {
        const result = await API.recordVitals(data);
        showToast('Vitals recorded successfully', 'success');
        if (result.alerts && result.alerts.length) {
            result.alerts.forEach(a => showToast(`Alert: ${a.vital} is ${a.status} (${a.value} ${a.unit})`, 'warning'));
        }
        form.reset();
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

/* ==========================================================
   PRESCRIPTIONS
   ========================================================== */

async function renderPrescriptions(container) {
    let data;
    try {
        data = await API.getPrescriptions();
    } catch { data = { prescriptions: [] }; }

    const prescriptions = data.prescriptions || [];

    container.innerHTML = `
        <h2 style="margin-bottom: 1.5rem;">Prescriptions</h2>
        <div class="card">
            <div class="card-body" style="padding: 0;">
                <table class="data-table">
                    <thead>
                        <tr>
                            <th>Medication</th>
                            <th>Dosage</th>
                            <th>Frequency</th>
                            <th>Duration</th>
                            <th>Route</th>
                            <th>Prescribed</th>
                            <th>Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${prescriptions.length ? prescriptions.map(p => `
                            <tr>
                                <td style="font-weight: 600;">${escapeHtml(p.medication_name)}</td>
                                <td>${escapeHtml(p.dosage)}</td>
                                <td>${escapeHtml(p.frequency)}</td>
                                <td>${escapeHtml(p.duration || '-')}</td>
                                <td>${escapeHtml(p.route)}</td>
                                <td>${p.prescribed_date || '-'}</td>
                                <td>${p.is_active ? '<span class="badge badge-completed">Active</span>' : '<span class="badge badge-cancelled">Inactive</span>'}</td>
                            </tr>
                        `).join('') : '<tr class="empty-row"><td colspan="7">No prescriptions found</td></tr>'}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

/* ==========================================================
   MODALS
   ========================================================== */

function closeModal() {
    const overlay = document.querySelector('.modal-overlay');
    if (overlay) overlay.remove();
}

function showPatientModal() {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.onclick = (e) => { if (e.target === modal) closeModal(); };
    modal.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h3>Register New Patient</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <form id="patientForm" onsubmit="handlePatientSubmit(event)">
                    <div class="form-row">
                        <div class="form-group">
                            <label>First Name *</label>
                            <input type="text" class="form-control" name="first_name" required>
                        </div>
                        <div class="form-group">
                            <label>Last Name *</label>
                            <input type="text" class="form-control" name="last_name" required>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Email *</label>
                        <input type="email" class="form-control" name="email" required>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Phone</label>
                            <input type="tel" class="form-control" name="phone">
                        </div>
                        <div class="form-group">
                            <label>Date of Birth</label>
                            <input type="date" class="form-control" name="date_of_birth">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Gender</label>
                            <select class="form-control" name="gender">
                                <option value="">Select...</option>
                                <option value="Male">Male</option>
                                <option value="Female">Female</option>
                                <option value="Other">Other</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Blood Type</label>
                            <select class="form-control" name="blood_type">
                                <option value="">Select...</option>
                                <option>A+</option><option>A-</option>
                                <option>B+</option><option>B-</option>
                                <option>AB+</option><option>AB-</option>
                                <option>O+</option><option>O-</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Allergies</label>
                        <textarea class="form-control" name="allergies" placeholder="Known allergies..."></textarea>
                    </div>
                    <div class="modal-footer" style="padding: 0; border: none; margin-top: 1rem;">
                        <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                        <button type="submit" class="btn btn-primary">Register Patient</button>
                    </div>
                </form>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

async function handlePatientSubmit(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {};
    for (const [key, val] of fd.entries()) { if (val) data[key] = val; }
    try {
        await API.createPatient(data);
        showToast('Patient registered successfully', 'success');
        closeModal();
        Router.navigate('patients');
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

function showDoctorModal() {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.onclick = (e) => { if (e.target === modal) closeModal(); };
    modal.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h3>Add New Doctor</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <form id="doctorForm" onsubmit="handleDoctorSubmit(event)">
                    <div class="form-row">
                        <div class="form-group">
                            <label>First Name *</label>
                            <input type="text" class="form-control" name="first_name" required>
                        </div>
                        <div class="form-group">
                            <label>Last Name *</label>
                            <input type="text" class="form-control" name="last_name" required>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Email *</label>
                        <input type="email" class="form-control" name="email" required>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Specialization *</label>
                            <select class="form-control" name="specialization" required>
                                <option value="">Select...</option>
                                ${(AppState.specializations.length ? AppState.specializations : [
                                    'General Practice','Internal Medicine','Pediatrics','Dermatology',
                                    'Cardiology','Orthopedics','Neurology','Psychiatry',
                                ]).map(s => `<option value="${s}">${s}</option>`).join('')}
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Years of Experience</label>
                            <input type="number" class="form-control" name="years_of_experience" value="0" min="0">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>License Number</label>
                            <input type="text" class="form-control" name="license_number">
                        </div>
                        <div class="form-group">
                            <label>Consultation Fee ($)</label>
                            <input type="number" class="form-control" name="consultation_fee" value="0" step="0.01" min="0">
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Bio</label>
                        <textarea class="form-control" name="bio" placeholder="Professional background..."></textarea>
                    </div>
                    <div class="modal-footer" style="padding: 0; border: none; margin-top: 1rem;">
                        <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                        <button type="submit" class="btn btn-primary">Add Doctor</button>
                    </div>
                </form>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

async function handleDoctorSubmit(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {};
    for (const [key, val] of fd.entries()) {
        if (val === '') continue;
        data[key] = ['years_of_experience'].includes(key) ? parseInt(val)
                   : ['consultation_fee'].includes(key) ? parseFloat(val) : val;
    }
    try {
        await API.createDoctor(data);
        showToast('Doctor added successfully', 'success');
        closeModal();
        Router.navigate('doctors');
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

function showAppointmentModal() { _showAppointmentForm(); }
function showAppointmentModalForPatient(patientId) { _showAppointmentForm(patientId, null); }
function showAppointmentModalForDoctor(doctorId) { _showAppointmentForm(null, doctorId); }

async function _showAppointmentForm(prePatient, preDoctor) {
    let patients = [], doctors = [];
    try {
        const pd = await API.getPatients();
        patients = pd.patients || [];
        const dd = await API.getDoctors();
        doctors = dd.doctors || [];
    } catch {}

    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.onclick = (e) => { if (e.target === modal) closeModal(); };
    modal.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h3>Book Appointment</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <form id="appointmentForm" onsubmit="handleAppointmentSubmit(event)">
                    <div class="form-row">
                        <div class="form-group">
                            <label>Patient *</label>
                            <select class="form-control" name="patient_id" required>
                                <option value="">Select patient...</option>
                                ${patients.map(p => `<option value="${p.id}" ${p.id === prePatient ? 'selected' : ''}>${escapeHtml(p.full_name)}</option>`).join('')}
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Doctor *</label>
                            <select class="form-control" name="doctor_id" required>
                                <option value="">Select doctor...</option>
                                ${doctors.map(d => `<option value="${d.id}" ${d.id === preDoctor ? 'selected' : ''}>${escapeHtml(d.full_name)} - ${escapeHtml(d.specialization)}</option>`).join('')}
                            </select>
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Date *</label>
                            <input type="date" class="form-control" name="scheduled_date" required>
                        </div>
                        <div class="form-group">
                            <label>Time *</label>
                            <input type="time" class="form-control" name="scheduled_time" required>
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Type</label>
                            <select class="form-control" name="appointment_type">
                                <option value="general">General Checkup</option>
                                <option value="follow_up">Follow-up</option>
                                <option value="specialist">Specialist Consultation</option>
                                <option value="urgent">Urgent Care</option>
                                <option value="routine">Routine Visit</option>
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Duration (min)</label>
                            <input type="number" class="form-control" name="duration_minutes" value="30" min="15" max="120" step="15">
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Reason</label>
                        <textarea class="form-control" name="reason" placeholder="Reason for visit..."></textarea>
                    </div>
                    <div class="form-group">
                        <label><input type="checkbox" name="is_video" checked> Video consultation</label>
                    </div>
                    <div class="modal-footer" style="padding: 0; border: none; margin-top: 1rem;">
                        <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                        <button type="submit" class="btn btn-primary">Book Appointment</button>
                    </div>
                </form>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

async function handleAppointmentSubmit(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {
        patient_id: fd.get('patient_id'),
        doctor_id: fd.get('doctor_id'),
        scheduled_date: fd.get('scheduled_date'),
        scheduled_time: fd.get('scheduled_time'),
        appointment_type: fd.get('appointment_type') || 'general',
        duration_minutes: parseInt(fd.get('duration_minutes') || '30'),
        reason: fd.get('reason') || '',
        is_video: fd.has('is_video'),
    };
    try {
        await API.createAppointment(data);
        showToast('Appointment booked successfully', 'success');
        closeModal();
        Router.navigate('appointments');
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

function showConsultationModal() {
    _showConsultationForm();
}

async function _showConsultationForm() {
    let patients = [], doctors = [];
    try {
        const pd = await API.getPatients();
        patients = pd.patients || [];
        const dd = await API.getDoctors();
        doctors = dd.doctors || [];
    } catch {}

    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.onclick = (e) => { if (e.target === modal) closeModal(); };
    modal.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h3>Start Consultation</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <form id="consultForm" onsubmit="handleConsultSubmit(event)">
                    <div class="form-row">
                        <div class="form-group">
                            <label>Patient *</label>
                            <select class="form-control" name="patient_id" required>
                                <option value="">Select patient...</option>
                                ${patients.map(p => `<option value="${p.id}">${escapeHtml(p.full_name)}</option>`).join('')}
                            </select>
                        </div>
                        <div class="form-group">
                            <label>Doctor *</label>
                            <select class="form-control" name="doctor_id" required>
                                <option value="">Select doctor...</option>
                                ${doctors.map(d => `<option value="${d.id}">${escapeHtml(d.full_name)}</option>`).join('')}
                            </select>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Chief Complaint</label>
                        <textarea class="form-control" name="chief_complaint" placeholder="Describe the main complaint..."></textarea>
                    </div>
                    <div class="form-group">
                        <label><input type="checkbox" name="is_video" checked> Video consultation</label>
                    </div>
                    <div class="modal-footer" style="padding: 0; border: none; margin-top: 1rem;">
                        <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                        <button type="submit" class="btn btn-success">Start Consultation</button>
                    </div>
                </form>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

async function handleConsultSubmit(e) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {
        patient_id: fd.get('patient_id'),
        doctor_id: fd.get('doctor_id'),
        chief_complaint: fd.get('chief_complaint') || '',
        is_video: fd.has('is_video'),
    };
    try {
        await API.startConsultation(data);
        showToast('Consultation started', 'success');
        closeModal();
        Router.navigate('consultations');
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

function showPrescriptionModal(consultationId) {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.onclick = (e) => { if (e.target === modal) closeModal(); };
    modal.innerHTML = `
        <div class="modal">
            <div class="modal-header">
                <h3>Add Prescription</h3>
                <button class="modal-close" onclick="closeModal()">&times;</button>
            </div>
            <div class="modal-body">
                <form id="prescriptionForm" onsubmit="handlePrescriptionSubmit(event, '${consultationId}')">
                    <div class="form-group">
                        <label>Medication Name *</label>
                        <input type="text" class="form-control" name="medication_name" required placeholder="e.g., Amoxicillin">
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Dosage *</label>
                            <input type="text" class="form-control" name="dosage" required placeholder="e.g., 500mg">
                        </div>
                        <div class="form-group">
                            <label>Frequency *</label>
                            <input type="text" class="form-control" name="frequency" required placeholder="e.g., 3 times daily">
                        </div>
                    </div>
                    <div class="form-row">
                        <div class="form-group">
                            <label>Duration</label>
                            <input type="text" class="form-control" name="duration" placeholder="e.g., 7 days">
                        </div>
                        <div class="form-group">
                            <label>Route</label>
                            <select class="form-control" name="route">
                                <option value="oral">Oral</option>
                                <option value="topical">Topical</option>
                                <option value="injection">Injection</option>
                                <option value="inhalation">Inhalation</option>
                                <option value="sublingual">Sublingual</option>
                            </select>
                        </div>
                    </div>
                    <div class="form-group">
                        <label>Instructions</label>
                        <textarea class="form-control" name="instructions" placeholder="Special instructions..."></textarea>
                    </div>
                    <div class="modal-footer" style="padding: 0; border: none; margin-top: 1rem;">
                        <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
                        <button type="submit" class="btn btn-primary">Add Prescription</button>
                    </div>
                </form>
            </div>
        </div>
    `;
    document.body.appendChild(modal);
}

async function handlePrescriptionSubmit(e, consultationId) {
    e.preventDefault();
    const fd = new FormData(e.target);
    const data = {};
    for (const [key, val] of fd.entries()) { if (val) data[key] = val; }
    try {
        await API.addPrescription(consultationId, data);
        showToast('Prescription added', 'success');
        closeModal();
        Router.navigate('consultations/' + consultationId);
    } catch (err) { showToast('Error: ' + err.message, 'error'); }
}

function showVitalsModal(patientId) {
    Router.navigate('vitals');
}

/* ==========================================================
   APP SHELL
   ========================================================== */

function renderAppShell() {
    const root = document.getElementById('root');
    root.innerHTML = `
        <div class="app-container">
            <aside class="sidebar">
                <div class="sidebar-brand">
                    <span class="brand-icon">&#x1F3E5;</span>
                    <div>
                        <span class="brand-text">TeleHealthConnect</span>
                        <span class="brand-sub">Telemedicine Platform</span>
                    </div>
                </div>
                <nav class="sidebar-nav">
                    <div class="nav-item active" data-view="dashboard" onclick="Router.navigate('dashboard')">
                        <span class="nav-icon">&#x1F4CA;</span> Dashboard
                    </div>
                    <div class="nav-item" data-view="patients" onclick="Router.navigate('patients')">
                        <span class="nav-icon">&#x1F464;</span> Patients
                    </div>
                    <div class="nav-item" data-view="doctors" onclick="Router.navigate('doctors')">
                        <span class="nav-icon">&#x1F9D1;</span> Doctors
                    </div>
                    <div class="nav-item" data-view="appointments" onclick="Router.navigate('appointments')">
                        <span class="nav-icon">&#x1F4C5;</span> Appointments
                    </div>
                    <div class="nav-item" data-view="consultations" onclick="Router.navigate('consultations')">
                        <span class="nav-icon">&#x1F4AC;</span> Consultations
                    </div>
                    <div class="nav-item" data-view="vitals" onclick="Router.navigate('vitals')">
                        <span class="nav-icon">&#x2764;</span> Vitals
                    </div>
                    <div class="nav-item" data-view="prescriptions" onclick="Router.navigate('prescriptions')">
                        <span class="nav-icon">&#x1F48A;</span> Prescriptions
                    </div>
                </nav>
                <div class="sidebar-footer">
                    TeleHealthConnect v1.0.0
                </div>
            </aside>
            <main class="main-content">
                <header class="topbar">
                    <div class="topbar-title">TeleHealthConnect</div>
                    <div class="topbar-actions">
                        <span style="font-size: 0.85rem; color: var(--text-secondary);">Telemedicine Dashboard</span>
                    </div>
                </header>
                <div class="page-content">
                    <div class="loading-screen">
                        <div class="loading-spinner"></div>
                        <p>Loading...</p>
                    </div>
                </div>
            </main>
        </div>
        <div class="toast-container"></div>
    `;
}

/* ==========================================================
   INITIALIZATION
   ========================================================== */

document.addEventListener('DOMContentLoaded', () => {
    renderAppShell();
    Router.init();
});
