const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

function getToken() {
  return localStorage.getItem('authToken');
}

export async function apiCall(endpoint, options = {}) {
  const token = getToken();
  const isFormData = options.body instanceof FormData;
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...options.headers,
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${API_URL}${endpoint}`, { ...options, headers });

  if (response.status === 401) {
    localStorage.removeItem('authToken');
    localStorage.removeItem('authUser');
  }

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      // response had no JSON body
    }
    throw new Error(detail);
  }

  if (response.status === 204) return null;
  return response.json();
}

export const authAPI = {
  login: (identifier, password, role) =>
    apiCall('/auth/login', { method: 'POST', body: JSON.stringify({ identifier, password, role }) }),
  register: (payload) => apiCall('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
};

export const accountAPI = {
  changePassword: (currentPassword, newPassword) =>
    apiCall('/account/change-password', { method: 'POST', body: JSON.stringify({ currentPassword, newPassword }) }),
  updateProfile: (payload) => apiCall('/account/profile', { method: 'PATCH', body: JSON.stringify(payload) }),
};

export const notificationsAPI = {
  list: () => apiCall('/notifications'),
  markRead: (id) => apiCall(`/notifications/${id}/read`, { method: 'POST' }),
  markAllRead: () => apiCall('/notifications/read-all', { method: 'POST' }),
};

export const patientAPI = {
  getProfile: () => apiCall('/patients/profile'),
  getOverview: () => apiCall('/patients/overview'),
  getReports: () => apiCall('/patients/reports'),
  getTimeline: () => apiCall('/patients/timeline'),
  getBrief: () => apiCall('/patients/brief'),
  getTrends: () => apiCall('/patients/trends'),
  getKnowledgeGraph: () => apiCall('/patients/knowledge-graph'),
  getConsents: () => apiCall('/patients/consents'),
  setConsent: (hospitalId, payload) => apiCall(`/patients/consents/${hospitalId}`, { method: 'PUT', body: JSON.stringify(payload) }),
  resetConsent: (hospitalId) => apiCall(`/patients/consents/${hospitalId}`, { method: 'DELETE' }),
  getAuditLog: () => apiCall('/patients/audit-log'),
  getAppointments: () => apiCall('/patients/appointments'),
  cancelAppointment: (id) => apiCall(`/patients/appointments/${id}/cancel`, { method: 'POST' }),
  ask: (question) => apiCall('/patients/ask', { method: 'POST', body: JSON.stringify({ question }) }),
  uploadReport: (formData) => apiCall('/patients/reports/upload', { method: 'POST', body: formData }),
  deleteReport: (id) => apiCall(`/patients/reports/${id}`, { method: 'DELETE' }),
  analyzeReport: (id) => apiCall(`/patients/reports/${id}/analyze`, { method: 'POST' }),
  downloadReport: async (id, filename) => {
    const blob = await fetchReportBlob(id);
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    window.URL.revokeObjectURL(url);
  },
  viewReport: async (id) => {
    // window.open must run synchronously inside the click handler, or the
    // browser no longer treats it as user-initiated and silently blocks it as
    // a popup - so open the tab first, then point it at the file once fetched.
    const tab = window.open('', '_blank');
    try {
      const blob = await fetchReportBlob(id);
      const url = window.URL.createObjectURL(blob);
      if (tab) {
        // No `download` attribute and no forced click-through - just hand the
        // browser a file URL, same as clicking a plain link to a PDF/image,
        // so it renders in its native viewer instead of saving to disk.
        tab.location.href = url;
      }
      setTimeout(() => window.URL.revokeObjectURL(url), 60000);
    } catch (err) {
      tab?.close();
      throw err;
    }
  },
};

async function fetchReportBlob(id) {
  const token = getToken();
  const response = await fetch(`${API_URL}/patients/reports/${id}/download`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error('Could not load report file');
  return response.blob();
}

export const hospitalAPI = {
  getStats: () => apiCall('/hospital/stats'),
  searchPatient: (ehrId) => apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}`),
  createVisit: (visit) => apiCall('/hospital/visits', { method: 'POST', body: JSON.stringify(visit) }),
  getRecentVisits: () => apiCall('/hospital/visits/recent'),
  getBrief: (ehrId) => apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}/brief`),
  getTrends: (ehrId) => apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}/trends`),
  getFirstOccurrence: (ehrId, term) =>
    apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}/graph/first-occurrence?term=${encodeURIComponent(term)}`),
  getEventsBetween: (ehrId, start, end) =>
    apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}/graph/between?start=${start}&end=${end}`),
  getKnowledgeGraph: (ehrId) => apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}/knowledge-graph`),
  askAboutPatient: (ehrId, question) =>
    apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}/ask`, { method: 'POST', body: JSON.stringify({ question }) }),
  addAllergy: (ehrId, allergen, notes) =>
    apiCall(`/hospital/patients/${encodeURIComponent(ehrId)}/allergies`, {
      method: 'POST',
      body: JSON.stringify({ allergen, notes }),
    }),
  getAppointments: (date) => apiCall(`/hospital/appointments${date ? `?appt_date=${date}` : ''}`),
  createAppointment: (payload) => apiCall('/hospital/appointments', { method: 'POST', body: JSON.stringify(payload) }),
  updateAppointmentStatus: (id, status, notes) =>
    apiCall(`/hospital/appointments/${id}/status`, { method: 'PATCH', body: JSON.stringify({ status, notes }) }),
  rescheduleAppointment: (id, scheduledDate, scheduledTime) =>
    apiCall(`/hospital/appointments/${id}/reschedule`, {
      method: 'PATCH',
      body: JSON.stringify({ scheduledDate, scheduledTime }),
    }),
  verifyReport: (id) => apiCall(`/hospital/reports/${id}/verify`, { method: 'POST' }),
  getDepartments: () => apiCall('/hospital/departments'),
  createDepartment: (name) => apiCall('/hospital/departments', { method: 'POST', body: JSON.stringify({ name }) }),
  getDoctors: () => apiCall('/hospital/doctors'),
  createDoctor: (payload) => apiCall('/hospital/doctors', { method: 'POST', body: JSON.stringify(payload) }),
  updateDoctor: (id, payload) => apiCall(`/hospital/doctors/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteDoctor: (id) => apiCall(`/hospital/doctors/${id}`, { method: 'DELETE' }),
  deleteDepartment: (id) => apiCall(`/hospital/departments/${id}`, { method: 'DELETE' }),
};

export const adminAPI = {
  getStats: () => apiCall('/admin/stats'),
  getPatients: () => apiCall('/admin/patients'),
  getHospitals: () => apiCall('/admin/hospitals'),
  provisionHospital: (payload) => apiCall('/admin/hospitals', { method: 'POST', body: JSON.stringify(payload) }),
  getReportsStatus: () => apiCall('/admin/reports/status'),
  getAnalytics: () => apiCall('/admin/analytics'),
  getGeminiKeyStatus: () => apiCall('/admin/settings/gemini-key'),
  setGeminiKey: (apiKey) => apiCall('/admin/settings/gemini-key', { method: 'POST', body: JSON.stringify({ apiKey }) }),
};
