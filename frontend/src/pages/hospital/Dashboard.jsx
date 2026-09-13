import { AlertCircle, Calendar, FileCheck, Hospital, LayoutDashboard, Search, Settings, Stethoscope, Users } from 'lucide-react';
import { useEffect, useState } from 'react';
import AccountSettingsModal from '../../components/AccountSettingsModal';
import AskPatient from '../../components/AskPatient';
import GraphExplorer from '../../components/GraphExplorer';
import HealthKnowledgeGraph from '../../components/HealthKnowledgeGraph';
import HealthTrends from '../../components/HealthTrends';
import IntelligenceBrief from '../../components/IntelligenceBrief';
import DashboardShell from '../../components/layout/DashboardShell';
import Sidebar from '../../components/layout/Sidebar';
import NotificationBell from '../../components/NotificationBell';
import StatCard from '../../components/StatCard';
import { useAuth } from '../../hooks/useAuth';
import { hospitalAPI } from '../../services/api';
import { formatDateTime } from '../../utils/format';

const NAV_ITEMS = [
  { key: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { key: 'appointments', label: 'Appointments', icon: Calendar },
  { key: 'doctors', label: 'Doctors & Departments', icon: Stethoscope },
  { key: 'lookup', label: 'Patient Lookup', icon: Search },
];

const TAB_TITLES = {
  dashboard: ['Dashboard', 'Overview of your hospital activity'],
  appointments: ['Appointments', 'Upcoming and booked visits'],
  doctors: ['Doctors & Departments', 'Manage your clinical staff'],
  lookup: ['Patient Lookup', 'Search cross-hospital patient history'],
};

export default function HospitalDashboard() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('dashboard');
  const [stats, setStats] = useState(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [recentVisits, setRecentVisits] = useState([]);
  const [ehrId, setEhrId] = useState('');
  const [patient, setPatient] = useState(null);
  const [brief, setBrief] = useState(null);
  const [trends, setTrends] = useState(null);
  const [searchError, setSearchError] = useState('');
  const [searching, setSearching] = useState(false);
  const [visitForm, setVisitForm] = useState({ doctorName: '', department: '', diagnosis: '', clinicalNotes: '', medications: '' });
  const [visitError, setVisitError] = useState('');
  const [visitSuccess, setVisitSuccess] = useState('');
  const [savingVisit, setSavingVisit] = useState(false);
  const [allergen, setAllergen] = useState('');
  const [allergyError, setAllergyError] = useState('');
  const [savingAllergy, setSavingAllergy] = useState(false);
  const [appointments, setAppointments] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [apptForm, setApptForm] = useState({ doctorName: '', department: '', scheduledDate: '', scheduledTime: '', reason: '' });
  const [apptError, setApptError] = useState('');
  const [apptSuccess, setApptSuccess] = useState('');
  const [bookingAppt, setBookingAppt] = useState(false);
  const [verifyingId, setVerifyingId] = useState(null);
  const [verifyError, setVerifyError] = useState('');

  const loadDashboard = async () => {
    const [s, v, a, d] = await Promise.all([
      hospitalAPI.getStats(),
      hospitalAPI.getRecentVisits(),
      hospitalAPI.getAppointments(),
      hospitalAPI.getDoctors(),
    ]);
    setStats(s);
    setRecentVisits(v);
    setAppointments(a);
    setDoctors(d);
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!ehrId.trim()) { setSearchError('Please enter an EHR ID'); return; }
    setSearching(true);
    setSearchError('');
    setPatient(null);
    setBrief(null);
    setTrends(null);
    try {
      const [result, briefResult, trendsResult] = await Promise.all([
        hospitalAPI.searchPatient(ehrId.trim()),
        hospitalAPI.getBrief(ehrId.trim()),
        hospitalAPI.getTrends(ehrId.trim()),
      ]);
      setPatient(result);
      setBrief(briefResult);
      setTrends(trendsResult);
    } catch (err) {
      setSearchError(err.message === 'Not Found' ? 'Patient not found' : err.message);
    } finally {
      setSearching(false);
    }
  };

  const refreshPatient = async () => {
    const [result, briefResult, trendsResult] = await Promise.all([
      hospitalAPI.searchPatient(patient.ehrId),
      hospitalAPI.getBrief(patient.ehrId),
      hospitalAPI.getTrends(patient.ehrId),
    ]);
    setPatient(result);
    setBrief(briefResult);
    setTrends(trendsResult);
  };

  const handleAddAllergy = async (e) => {
    e.preventDefault();
    if (!allergen.trim()) return;
    setSavingAllergy(true);
    setAllergyError('');
    try {
      await hospitalAPI.addAllergy(patient.ehrId, allergen.trim());
      setAllergen('');
      await refreshPatient();
    } catch (err) {
      setAllergyError(err.message || 'Could not record allergy');
    } finally {
      setSavingAllergy(false);
    }
  };

  const handleCreateVisit = async (e) => {
    e.preventDefault();
    if (!patient) { setVisitError('Search for a patient first'); return; }
    setSavingVisit(true);
    setVisitError('');
    setVisitSuccess('');
    try {
      await hospitalAPI.createVisit({ ehrId: patient.ehrId, ...visitForm });
      setVisitSuccess('Visit saved and timeline updated!');
      setVisitForm({ doctorName: '', department: '', diagnosis: '', clinicalNotes: '', medications: '' });
      await refreshPatient();
      loadDashboard();
    } catch (err) {
      setVisitError(err.message || 'Could not save visit');
    } finally {
      setSavingVisit(false);
    }
  };

  const handleBookAppointment = async (e) => {
    e.preventDefault();
    if (!patient) { setApptError('Search for a patient first'); return; }
    setBookingAppt(true);
    setApptError('');
    setApptSuccess('');
    try {
      await hospitalAPI.createAppointment({ ehrId: patient.ehrId, ...apptForm });
      setApptSuccess('Appointment booked!');
      setApptForm({ doctorName: '', department: '', scheduledDate: '', scheduledTime: '', reason: '' });
      await loadDashboard();
    } catch (err) {
      setApptError(err.message || 'Could not book appointment');
    } finally {
      setBookingAppt(false);
    }
  };

  const handleAppointmentStatus = async (id, status) => {
    try {
      await hospitalAPI.updateAppointmentStatus(id, status);
      await loadDashboard();
    } catch (err) {
      setApptError(err.message || 'Could not update appointment');
    }
  };

  const handleVerifyReport = async (reportId) => {
    setVerifyingId(reportId);
    setVerifyError('');
    try {
      await hospitalAPI.verifyReport(reportId);
      await refreshPatient();
    } catch (err) {
      setVerifyError(err.message || 'Could not verify report');
    } finally {
      setVerifyingId(null);
    }
  };

  const [title, subtitle] = TAB_TITLES[activeTab];

  return (
    <DashboardShell
      sidebar={
        <Sidebar
          subtitle={user?.hospitalName || 'Hospital Portal'}
          navItems={NAV_ITEMS}
          activeTab={activeTab}
          onTabChange={setActiveTab}
          onLogout={logout}
        />
      }
      pageTitle={title}
      pageSubtitle={subtitle}
      headerRight={
        <>
          <NotificationBell />
          <button onClick={() => setSettingsOpen(true)} className="p-2 hover:bg-gray-100 rounded-lg transition"><Settings className="w-5 h-5 text-gray-600" /></button>
        </>
      }
    >
      {settingsOpen && <AccountSettingsModal onClose={() => setSettingsOpen(false)} />}

      <datalist id="doctor-options">
        {doctors.filter((d) => d.isActive).map((d) => (
          <option key={d.id} value={d.fullName}>{d.specialization || d.departmentName || ''}</option>
        ))}
      </datalist>

      {activeTab === 'dashboard' && (
        <>
          {stats && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <StatCard label="Patients Registered" value={stats.patientsRegistered} icon={<Users className="w-6 h-6" />} color="blue" />
              <StatCard label="Reports Analyzed" value={stats.reportsAnalyzed} icon={<FileCheck className="w-6 h-6" />} color="green" />
              <StatCard label="Active Visits" value={stats.activeVisits} icon={<Hospital className="w-6 h-6" />} color="orange" />
            </div>
          )}

          <div className="bg-white border border-gray-100 rounded-xl shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b bg-gray-50"><h3 className="font-bold text-gray-900">Recent Hospital Visits</h3></div>
            {recentVisits.length === 0 ? (
              <div className="px-6 py-8 text-center text-gray-600">No visits recorded yet</div>
            ) : (
              <div className="divide-y">
                {recentVisits.map((visit, idx) => (
                  <div key={idx} className="px-6 py-4 hover:bg-gray-50">
                    <div className="flex justify-between items-center">
                      <div>
                        <p className="font-medium">{visit.patientName}</p>
                        <p className="text-sm text-gray-600">{visit.ehrId} • {visit.lastVisit}</p>
                      </div>
                      <span className={`px-3 py-1 rounded-full text-xs font-medium ${visit.status === 'Active' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}`}>
                        {visit.status}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}

      {activeTab === 'doctors' && <DoctorsPanel doctors={doctors} onChanged={loadDashboard} startExpanded />}

      {activeTab === 'appointments' && (
        <div className="bg-white border border-gray-100 rounded-xl shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b bg-gray-50 flex items-center gap-2">
            <Calendar className="w-5 h-5 text-gray-600" />
            <h3 className="font-bold text-gray-900">Upcoming Appointments</h3>
          </div>
          {appointments.length === 0 ? (
            <div className="px-6 py-8 text-center text-gray-600">No upcoming appointments</div>
          ) : (
            <div className="divide-y">
              {appointments.map((a) => (
                <div key={a.id} className="px-6 py-4 flex justify-between items-center gap-3">
                  <div>
                    <p className="font-medium text-gray-900">{a.patientName} <span className="text-xs text-gray-500 font-mono">{a.ehrId}</span></p>
                    <p className="text-sm text-gray-600">{a.doctorName} • {a.department} • {a.scheduledDate} at {a.scheduledTime.slice(0, 5)}</p>
                    {a.reason && <p className="text-xs text-gray-500 mt-0.5">{a.reason}</p>}
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className={`text-xs font-medium px-2 py-0.5 rounded-full capitalize ${
                      a.status === 'scheduled' ? 'bg-blue-100 text-blue-700' :
                      a.status === 'completed' ? 'bg-green-100 text-green-700' :
                      a.status === 'no_show' ? 'bg-amber-100 text-amber-700' : 'bg-gray-100 text-gray-600'
                    }`}>
                      {a.status.replace('_', ' ')}
                    </span>
                    {a.status === 'scheduled' && (
                      <>
                        <button onClick={() => handleAppointmentStatus(a.id, 'completed')} className="text-xs font-medium text-green-700 hover:underline">Complete</button>
                        <button onClick={() => handleAppointmentStatus(a.id, 'no_show')} className="text-xs font-medium text-amber-700 hover:underline">No-show</button>
                        <button onClick={() => handleAppointmentStatus(a.id, 'cancelled')} className="text-xs font-medium text-red-700 hover:underline">Cancel</button>
                      </>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {activeTab === 'lookup' && (
        <>
        <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6">
          <h3 className="font-bold text-lg text-gray-900 mb-1">Patient Lookup</h3>
          <p className="text-sm text-gray-600 mb-4">Search by EHR ID to view patient history</p>
          <form onSubmit={handleSearch} className="flex gap-2">
            <input
              type="text"
              placeholder="Enter EHR ID (e.g., EHR-2026-674574)"
              value={ehrId}
              onChange={(e) => setEhrId(e.target.value)}
              className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
            />
            <button type="submit" disabled={searching} className="bg-green-600 text-white px-6 py-2 rounded-lg hover:bg-green-700 transition disabled:opacity-50 flex items-center gap-2">
              <Search className="w-4 h-4" />
              {searching ? 'Searching...' : 'Search'}
            </button>
          </form>
          {searchError && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3 mt-4">{searchError}</div>}

          {patient && (
            <div className="bg-green-50 border border-green-200 rounded-lg p-4 mt-4 space-y-4">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div><p className="text-xs text-gray-600">Patient Name</p><p className="font-bold text-gray-900">{patient.name}</p></div>
                <div><p className="text-xs text-gray-600">EHR ID</p><p className="font-bold font-mono text-gray-900">{patient.ehrId}</p></div>
                <div><p className="text-xs text-gray-600">Age</p><p className="font-bold text-gray-900">{patient.age ?? '—'} years</p></div>
                <div><p className="text-xs text-gray-600">Blood Type</p><p className="font-bold text-gray-900">{patient.bloodType}</p></div>
              </div>

              <div>
                <h4 className="font-bold text-gray-900 mb-2 flex items-center gap-2"><AlertCircle className="w-4 h-4 text-red-500" /> Known Allergies</h4>
                {brief?.allergies.length > 0 ? (
                  <div className="flex flex-wrap gap-2 mb-3">
                    {brief.allergies.map((a, idx) => (
                      <span key={idx} className="bg-red-100 text-red-800 text-xs font-medium px-3 py-1 rounded-full">
                        {a.allergen} <span className="text-red-500">({a.hospital})</span>
                      </span>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-gray-600 mb-3">No allergies on file</p>
                )}
                {allergyError && <div className="bg-red-50 border border-red-200 text-red-800 text-xs rounded px-3 py-2 mb-2">{allergyError}</div>}
                <form onSubmit={handleAddAllergy} className="flex gap-2">
                  <input
                    type="text"
                    placeholder="Record a new allergy (e.g., Penicillin)"
                    value={allergen}
                    onChange={(e) => setAllergen(e.target.value)}
                    className="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-green-500"
                  />
                  <button type="submit" disabled={savingAllergy} className="bg-white border border-green-600 text-green-700 text-sm font-medium px-3 py-1.5 rounded-lg hover:bg-green-50 transition disabled:opacity-50">
                    {savingAllergy ? 'Saving...' : 'Add'}
                  </button>
                </form>
              </div>

              <div>
                <h4 className="font-bold text-gray-900 mb-2">Medical History (all hospitals)</h4>
                {patient.medicalHistory.length === 0 ? (
                  <p className="text-sm text-gray-600">No previous visits on record</p>
                ) : (
                  <div className="space-y-2">
                    {patient.medicalHistory.map((visit) => (
                      <div key={visit.id} className="bg-white border border-green-200 rounded p-3">
                        <div className="flex items-center justify-between gap-2">
                          <p className="font-medium text-gray-900">{visit.hospital} • {visit.visitDate}</p>
                          <span className={`text-xs font-medium px-2 py-0.5 rounded-full whitespace-nowrap ${visit.source === 'report' ? 'bg-purple-100 text-purple-700' : 'bg-green-100 text-green-700'}`}>
                            {visit.source === 'report' ? 'AI-read from report' : 'Hospital Visit'}
                          </span>
                        </div>
                        <p className="text-sm text-gray-700 mt-1">Diagnosis: {visit.diagnosis}</p>
                        {visit.details && <p className="text-xs text-gray-600 mt-1">{visit.details}</p>}
                        <p className="text-xs text-gray-400 mt-1">Recorded {formatDateTime(visit.recordedAt)}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {patient.reports.length > 0 && (
                <div>
                  <h4 className="font-bold text-gray-900 mb-2">Reports on File</h4>
                  {verifyError && <p className="text-xs text-red-600 mb-2">{verifyError}</p>}
                  <div className="space-y-2">
                    {patient.reports.map((report) => (
                      <div key={report.id} className="bg-white border border-green-200 rounded p-3">
                        <div className="flex justify-between items-start gap-3">
                          <div>
                            <p className="font-medium text-gray-900">{report.name}</p>
                            <p className="text-xs text-gray-600">{report.hospital} • {report.reportDate} • {report.reportType}</p>
                            <p className="text-xs text-gray-400">Uploaded {formatDateTime(report.uploadedAt)}</p>
                          </div>
                        </div>
                        {report.analysis?.status === 'done' && (
                          <div className="mt-2 bg-purple-50 border border-purple-200 rounded p-2">
                            {report.analysis.diagnosis && (
                              <p className="text-xs text-gray-800">
                                <span className="font-medium">AI-read diagnosis:</span> {report.analysis.diagnosis}{' '}
                                {report.analysis.confidence?.diagnosis && (
                                  <span className="text-[10px] font-semibold text-gray-500">({report.analysis.confidence.diagnosis} confidence)</span>
                                )}
                              </p>
                            )}
                            {report.analysis.summary && <p className="text-xs text-gray-600 italic mt-1">{report.analysis.summary}</p>}
                            {['Medium', 'Low'].includes(report.analysis.confidence?.diagnosis) && (
                              <p className="text-xs text-amber-700 mt-1 font-medium">Possible extraction — verify against source document.</p>
                            )}
                            {report.analysis.verifiedBy ? (
                              <p className="text-xs text-green-700 mt-2 font-medium">
                                ✓ Verified by {report.analysis.verifiedBy}
                              </p>
                            ) : report.hospital?.trim().toLowerCase() === user?.hospitalName?.trim().toLowerCase() ? (
                              <button
                                onClick={() => handleVerifyReport(report.id)}
                                disabled={verifyingId === report.id}
                                className="mt-2 text-xs font-medium text-green-700 bg-green-50 border border-green-200 rounded-lg px-2 py-1 hover:bg-green-100 transition disabled:opacity-50"
                              >
                                {verifyingId === report.id ? 'Verifying...' : 'Verify this analysis'}
                              </button>
                            ) : (
                              <p className="text-xs text-gray-400 mt-2">Not yet clinician-verified</p>
                            )}
                          </div>
                        )}
                        {!report.analysis && (
                          <p className="text-xs text-gray-400 mt-1">Not yet analyzed by the patient</p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        {patient && brief && <IntelligenceBrief brief={brief} />}

        {patient && (
          <HealthKnowledgeGraph key={patient.ehrId} onLoad={() => hospitalAPI.getKnowledgeGraph(patient.ehrId)} />
        )}

        {patient && trends && <HealthTrends series={trends} />}

        {patient && <AskPatient onAsk={(question) => hospitalAPI.askAboutPatient(patient.ehrId, question)} />}

        {patient && (
          <GraphExplorer
            onFirstOccurrence={(term) => hospitalAPI.getFirstOccurrence(patient.ehrId, term)}
            onEventsBetween={(start, end) => hospitalAPI.getEventsBetween(patient.ehrId, start, end)}
          />
        )}

        {patient && (
          <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6">
            <h3 className="font-bold text-lg text-gray-900 mb-4">Book Appointment for {patient.name}</h3>
            {apptError && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3 mb-3">{apptError}</div>}
            {apptSuccess && <div className="bg-green-50 border border-green-200 text-green-800 text-sm rounded px-4 py-3 mb-3">{apptSuccess}</div>}
            <form onSubmit={handleBookAppointment} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <input
                  placeholder="Doctor Name"
                  list="doctor-options"
                  value={apptForm.doctorName}
                  onChange={(e) => {
                    const name = e.target.value;
                    const match = doctors.find((d) => d.fullName === name);
                    setApptForm((p) => ({ ...p, doctorName: name, department: match?.departmentName || p.department }));
                  }}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
                />
                <input
                  placeholder="Department"
                  value={apptForm.department}
                  onChange={(e) => setApptForm((p) => ({ ...p, department: e.target.value }))}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <input
                  type="date"
                  value={apptForm.scheduledDate}
                  onChange={(e) => setApptForm((p) => ({ ...p, scheduledDate: e.target.value }))}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
                />
                <input
                  type="time"
                  value={apptForm.scheduledTime}
                  onChange={(e) => setApptForm((p) => ({ ...p, scheduledTime: e.target.value }))}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
                />
              </div>
              <input
                placeholder="Reason (optional)"
                value={apptForm.reason}
                onChange={(e) => setApptForm((p) => ({ ...p, reason: e.target.value }))}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
              />
              <button type="submit" disabled={bookingAppt} className="w-full bg-blue-600 text-white font-medium py-2 rounded-lg hover:bg-blue-700 transition disabled:opacity-50">
                {bookingAppt ? 'Booking...' : 'Book Appointment'}
              </button>
            </form>
          </div>
        )}

        {patient && (
          <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6">
            <h3 className="font-bold text-lg text-gray-900 mb-4">Create Hospital Visit for {patient.name}</h3>
            {visitError && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3 mb-3">{visitError}</div>}
            {visitSuccess && <div className="bg-green-50 border border-green-200 text-green-800 text-sm rounded px-4 py-3 mb-3">{visitSuccess}</div>}
            <form onSubmit={handleCreateVisit} className="space-y-3">
              <div className="grid grid-cols-2 gap-3">
                <input
                  placeholder="Doctor Name"
                  list="doctor-options"
                  value={visitForm.doctorName}
                  onChange={(e) => {
                    const name = e.target.value;
                    const match = doctors.find((d) => d.fullName === name);
                    setVisitForm((p) => ({ ...p, doctorName: name, department: match?.departmentName || p.department }));
                  }}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
                />
                <input
                  placeholder="Department"
                  value={visitForm.department}
                  onChange={(e) => setVisitForm((p) => ({ ...p, department: e.target.value }))}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
                />
              </div>
              <input
                placeholder="Diagnosis (e.g., Hypertension follow-up)"
                value={visitForm.diagnosis}
                onChange={(e) => setVisitForm((p) => ({ ...p, diagnosis: e.target.value }))}
                required
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
              />
              <textarea
                placeholder="Clinical Notes"
                value={visitForm.clinicalNotes}
                onChange={(e) => setVisitForm((p) => ({ ...p, clinicalNotes: e.target.value }))}
                rows={3}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
              />
              <textarea
                placeholder={'Medications, one per line as "Name | Dose | Frequency"'}
                value={visitForm.medications}
                onChange={(e) => setVisitForm((p) => ({ ...p, medications: e.target.value }))}
                rows={2}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-green-500"
              />
              <button type="submit" disabled={savingVisit} className="w-full bg-green-600 text-white font-medium py-2 rounded-lg hover:bg-green-700 transition disabled:opacity-50">
                {savingVisit ? 'Saving...' : 'Save Visit & Update Timeline'}
              </button>
            </form>
          </div>
        )}
        </>
      )}
    </DashboardShell>
  );
}

function DoctorsPanel({ doctors, onChanged, startExpanded = false }) {
  const [departments, setDepartments] = useState([]);
  const [expanded, setExpanded] = useState(startExpanded);
  const [deptName, setDeptName] = useState('');
  const [deptError, setDeptError] = useState('');
  const [savingDept, setSavingDept] = useState(false);
  const [docForm, setDocForm] = useState({ fullName: '', specialization: '', departmentId: '' });
  const [docError, setDocError] = useState('');
  const [savingDoc, setSavingDoc] = useState(false);

  const loadDepartments = async () => {
    setDepartments(await hospitalAPI.getDepartments());
  };

  useEffect(() => {
    if (expanded) loadDepartments();
  }, [expanded]);

  const handleAddDepartment = async (e) => {
    e.preventDefault();
    if (!deptName.trim()) return;
    setSavingDept(true);
    setDeptError('');
    try {
      await hospitalAPI.createDepartment(deptName.trim());
      setDeptName('');
      await loadDepartments();
    } catch (err) {
      setDeptError(err.message || 'Could not add department');
    } finally {
      setSavingDept(false);
    }
  };

  const handleAddDoctor = async (e) => {
    e.preventDefault();
    if (!docForm.fullName.trim()) return;
    setSavingDoc(true);
    setDocError('');
    try {
      await hospitalAPI.createDoctor({
        fullName: docForm.fullName.trim(),
        specialization: docForm.specialization.trim() || null,
        departmentId: docForm.departmentId ? Number(docForm.departmentId) : null,
      });
      setDocForm({ fullName: '', specialization: '', departmentId: '' });
      await onChanged();
    } catch (err) {
      setDocError(err.message || 'Could not add doctor');
    } finally {
      setSavingDoc(false);
    }
  };

  const toggleDoctorActive = async (doctor) => {
    await hospitalAPI.updateDoctor(doctor.id, { isActive: !doctor.isActive });
    await onChanged();
  };

  const handleDeleteDoctor = async (doctor) => {
    if (!window.confirm(`Remove ${doctor.fullName}? Any existing appointments will keep their doctor name but lose the link to this record.`)) return;
    setDocError('');
    try {
      await hospitalAPI.deleteDoctor(doctor.id);
      await onChanged();
    } catch (err) {
      setDocError(err.message || 'Could not remove doctor');
    }
  };

  const handleDeleteDepartment = async (department) => {
    if (!window.confirm(`Remove the "${department.name}" department? ${department.doctorCount} doctor(s) assigned to it will become unassigned, not deleted.`)) return;
    setDeptError('');
    try {
      await hospitalAPI.deleteDepartment(department.id);
      await loadDepartments();
      await onChanged();
    } catch (err) {
      setDeptError(err.message || 'Could not remove department');
    }
  };

  return (
    <div className="bg-white border border-gray-100 rounded-xl shadow-sm overflow-hidden">
      <button
        onClick={() => setExpanded((v) => !v)}
        className="w-full px-6 py-4 border-b bg-gray-50 flex items-center justify-between text-left"
      >
        <span className="font-bold text-gray-900">Doctors &amp; Departments ({doctors.length})</span>
        <span className="text-xs text-gray-500">{expanded ? 'Hide' : 'Manage'}</span>
      </button>

      {expanded && (
        <div className="p-6 space-y-6">
          <div>
            <h4 className="font-bold text-gray-900 mb-2">Departments</h4>
            {deptError && <p className="text-xs text-red-600 mb-2">{deptError}</p>}
            <div className="flex flex-wrap gap-2 mb-3">
              {departments.length === 0 ? (
                <p className="text-sm text-gray-500">No departments yet</p>
              ) : (
                departments.map((d) => (
                  <span key={d.id} className="bg-gray-100 text-gray-700 text-xs font-medium pl-3 pr-1.5 py-1 rounded-full inline-flex items-center gap-1.5">
                    {d.name} ({d.doctorCount})
                    <button
                      onClick={() => handleDeleteDepartment(d)}
                      title="Remove department"
                      className="text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-full w-4 h-4 flex items-center justify-center leading-none"
                    >
                      ×
                    </button>
                  </span>
                ))
              )}
            </div>
            <form onSubmit={handleAddDepartment} className="flex gap-2">
              <input
                placeholder="New department (e.g., Cardiology)"
                value={deptName}
                onChange={(e) => setDeptName(e.target.value)}
                className="flex-1 px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-green-500"
              />
              <button type="submit" disabled={savingDept} className="bg-white border border-green-600 text-green-700 text-sm font-medium px-3 py-1.5 rounded-lg hover:bg-green-50 transition disabled:opacity-50">
                {savingDept ? 'Adding...' : 'Add'}
              </button>
            </form>
          </div>

          <div>
            <h4 className="font-bold text-gray-900 mb-2">Doctors</h4>
            {doctors.length === 0 ? (
              <p className="text-sm text-gray-500 mb-3">No doctors registered yet</p>
            ) : (
              <div className="divide-y border rounded-lg mb-3">
                {doctors.map((d) => (
                  <div key={d.id} className="px-4 py-3 flex justify-between items-center gap-3">
                    <div>
                      <p className="font-medium text-gray-900">{d.fullName}</p>
                      <p className="text-xs text-gray-600">{d.specialization || 'General'} {d.departmentName ? `• ${d.departmentName}` : ''}</p>
                      <p className="text-xs text-gray-400">{d.appointmentsToday} today • {d.appointmentsUpcoming} upcoming</p>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${d.isActive ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                        {d.isActive ? 'Active' : 'Inactive'}
                      </span>
                      <button onClick={() => toggleDoctorActive(d)} className="text-xs font-medium text-blue-700 hover:underline">
                        {d.isActive ? 'Deactivate' : 'Reactivate'}
                      </button>
                      <button onClick={() => handleDeleteDoctor(d)} className="text-xs font-medium text-red-600 hover:underline">
                        Delete
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
            {docError && <p className="text-xs text-red-600 mb-2">{docError}</p>}
            <form onSubmit={handleAddDoctor} className="grid grid-cols-1 md:grid-cols-4 gap-2">
              <input
                placeholder="Doctor name"
                value={docForm.fullName}
                onChange={(e) => setDocForm((p) => ({ ...p, fullName: e.target.value }))}
                className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-green-500"
              />
              <input
                placeholder="Specialization"
                value={docForm.specialization}
                onChange={(e) => setDocForm((p) => ({ ...p, specialization: e.target.value }))}
                className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-green-500"
              />
              <select
                value={docForm.departmentId}
                onChange={(e) => setDocForm((p) => ({ ...p, departmentId: e.target.value }))}
                className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-green-500"
              >
                <option value="">No department</option>
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>{d.name}</option>
                ))}
              </select>
              <button type="submit" disabled={savingDoc} className="bg-white border border-green-600 text-green-700 text-sm font-medium px-3 py-1.5 rounded-lg hover:bg-green-50 transition disabled:opacity-50">
                {savingDoc ? 'Adding...' : 'Add Doctor'}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
