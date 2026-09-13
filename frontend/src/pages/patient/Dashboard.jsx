import {
  AlertCircle, Calendar, Download, Eye, FileText, Hospital, LayoutDashboard,
  ShieldCheck, Settings, Sparkles, Trash2, Upload,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import AccountSettingsModal from '../../components/AccountSettingsModal';
import AskPatient from '../../components/AskPatient';
import DashboardShell from '../../components/layout/DashboardShell';
import Sidebar from '../../components/layout/Sidebar';
import HealthKnowledgeGraph from '../../components/HealthKnowledgeGraph';
import HealthTrends from '../../components/HealthTrends';
import IntelligenceBrief from '../../components/IntelligenceBrief';
import NotificationBell from '../../components/NotificationBell';
import PrivacyTab from '../../components/PrivacyTab';
import StatCard from '../../components/StatCard';
import { useAuth } from '../../hooks/useAuth';
import { patientAPI } from '../../services/api';
import { formatDateTime } from '../../utils/format';

const NAV_ITEMS = [
  { key: 'overview', label: 'Dashboard', icon: LayoutDashboard },
  { key: 'reports', label: 'Reports', icon: FileText },
  { key: 'timeline', label: 'Timeline', icon: Calendar },
  { key: 'appointments', label: 'Appointments', icon: Hospital },
  { key: 'upload', label: 'Upload', icon: Upload },
  { key: 'privacy', label: 'Consent & Access', icon: ShieldCheck },
];

const TAB_TITLES = {
  overview: ['Dashboard', 'Your health at a glance'],
  reports: ['Reports', 'Uploaded documents and AI analysis'],
  timeline: ['Medical Timeline', 'Every visit and report, in order'],
  appointments: ['Appointments', 'Upcoming and past visits'],
  upload: ['Upload Report', 'Add a new medical document'],
  privacy: ['Consent & Access', 'Who can see your records, and who has'],
};

export default function PatientDashboard() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const [profile, setProfile] = useState(null);
  const [overview, setOverview] = useState(null);
  const [reports, setReports] = useState([]);
  const [timeline, setTimeline] = useState([]);
  const [brief, setBrief] = useState(null);
  const [trends, setTrends] = useState([]);
  const [loading, setLoading] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);

  const loadAll = async () => {
    setLoading(true);
    const [p, o, r, t, b, tr] = await Promise.all([
      patientAPI.getProfile(),
      patientAPI.getOverview(),
      patientAPI.getReports(),
      patientAPI.getTimeline(),
      patientAPI.getBrief(),
      patientAPI.getTrends(),
    ]);
    setProfile(p);
    setOverview(o);
    setReports(r);
    setTimeline(t);
    setBrief(b);
    setTrends(tr);
    setLoading(false);
  };

  useEffect(() => {
    loadAll();
  }, []);

  if (loading || !profile || !overview) {
    return <div className="flex items-center justify-center min-h-screen text-gray-600">Loading dashboard...</div>;
  }

  const [title, subtitle] = TAB_TITLES[activeTab];

  return (
    <DashboardShell
      sidebar={
        <Sidebar
          subtitle="Patient Portal"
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
      {settingsOpen && (
        <AccountSettingsModal
          profile={profile}
          onClose={() => setSettingsOpen(false)}
          onProfileUpdated={(updated) => setProfile(updated)}
        />
      )}

      <div className="bg-gradient-to-r from-blue-600 to-blue-700 text-white rounded-xl shadow-sm p-6">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <p className="text-blue-100 text-sm font-medium">Patient Name</p>
            <p className="text-xl font-bold mt-1">{profile.name}</p>
          </div>
          <div>
            <p className="text-blue-100 text-sm font-medium">EHR ID</p>
            <p className="text-lg font-mono font-bold mt-1 text-blue-50">{profile.ehrId}</p>
          </div>
          <div>
            <p className="text-blue-100 text-sm font-medium">Age &amp; Blood Type</p>
            <p className="text-xl font-bold mt-1">{profile.age ?? '—'} yrs • {profile.bloodType}</p>
          </div>
          <div>
            <p className="text-blue-100 text-sm font-medium">Last Visit</p>
            <p className="text-xl font-bold mt-1">{profile.lastVisit || 'No visits yet'}</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard label="Total Reports" value={overview.totalReports} description="Uploaded documents" icon={<FileText className="w-6 h-6" />} color="blue" />
        <StatCard label="Hospital Visits" value={overview.hospitalVisits} description="Total visits recorded" icon={<Hospital className="w-6 h-6" />} color="green" />
        <StatCard label="Active Conditions" value={overview.diagnoses.length} description="Diagnosed conditions" icon={<AlertCircle className="w-6 h-6" />} color="orange" />
      </div>

      <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6">
        {activeTab === 'overview' && <OverviewTab overview={overview} brief={brief} trends={trends} />}
        {activeTab === 'reports' && (
          <ReportsTab reports={reports} onChanged={loadAll} />
        )}
        {activeTab === 'timeline' && <TimelineTab timeline={timeline} />}
        {activeTab === 'appointments' && <AppointmentsTab />}
        {activeTab === 'upload' && <UploadTab onUploaded={loadAll} />}
        {activeTab === 'privacy' && <PrivacyTab />}
      </div>
    </DashboardShell>
  );
}

function OverviewTab({ overview, brief, trends }) {
  return (
    <div className="space-y-6">
      {brief && <IntelligenceBrief brief={brief} hideMedications />}
      <HealthKnowledgeGraph onLoad={() => patientAPI.getKnowledgeGraph()} />
      <HealthTrends series={trends} />
      <AskPatient onAsk={(question) => patientAPI.ask(question)} />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <h3 className="font-bold text-gray-900 mb-3 flex items-center gap-2">
            <AlertCircle className="w-5 h-5 text-blue-600" /> Major Diagnoses
          </h3>
          {overview.diagnoses.length === 0 ? (
            <p className="text-sm text-gray-600">No diagnoses recorded yet</p>
          ) : (
            <div className="space-y-2">
              {overview.diagnoses.map((d, idx) => (
                <span key={idx} className="inline-block bg-blue-100 text-blue-800 text-xs font-medium px-3 py-1 rounded-full mr-2">{d}</span>
              ))}
            </div>
          )}
        </div>
        <div className="bg-green-50 border border-green-200 rounded-lg p-4">
          <h3 className="font-bold text-gray-900 mb-3">Current Medications</h3>
          {overview.medications.length === 0 ? (
            <p className="text-sm text-gray-600">No medications recorded yet</p>
          ) : (
            <div className="space-y-2">
              {overview.medications.map((med, idx) => (
                <div key={idx} className="text-sm">
                  <p className="font-medium text-gray-900">{med.name}{med.dose ? ` - ${med.dose}` : ''}</p>
                  {med.frequency && <p className="text-gray-600 text-xs">{med.frequency}</p>}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function ConfidenceBadge({ level }) {
  if (!level) return null;
  const styles = {
    High: 'bg-green-100 text-green-700',
    Medium: 'bg-amber-100 text-amber-700',
    Low: 'bg-red-100 text-red-700',
  };
  return (
    <span className={`inline-block text-[10px] font-semibold px-1.5 py-0.5 rounded-full align-middle ${styles[level] || 'bg-gray-100 text-gray-600'}`}>
      {level} confidence
    </span>
  );
}

function ReportsTab({ reports, onChanged }) {
  const [analyzingId, setAnalyzingId] = useState(null);
  const [analyzeError, setAnalyzeError] = useState({});
  const [viewError, setViewError] = useState({});

  const handleDelete = async (id) => {
    await patientAPI.deleteReport(id);
    onChanged();
  };

  const handleView = async (id) => {
    setViewError((prev) => ({ ...prev, [id]: null }));
    try {
      await patientAPI.viewReport(id);
    } catch (err) {
      setViewError((prev) => ({ ...prev, [id]: err.message }));
    }
  };

  const handleAnalyze = async (id) => {
    setAnalyzingId(id);
    setAnalyzeError((prev) => ({ ...prev, [id]: null }));
    try {
      await patientAPI.analyzeReport(id);
      onChanged();
    } catch (err) {
      setAnalyzeError((prev) => ({ ...prev, [id]: err.message }));
    } finally {
      setAnalyzingId(null);
    }
  };

  if (reports.length === 0) {
    return (
      <div className="text-center py-8">
        <FileText className="w-12 h-12 text-gray-300 mx-auto mb-2" />
        <p className="text-gray-600">No reports uploaded yet</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {reports.map((report) => (
        <div key={report.id} className="border rounded-lg p-4 hover:bg-gray-50 transition">
          <div className="flex justify-between items-center">
            <div className="flex items-center gap-4 flex-1">
              <FileText className="w-8 h-8 text-blue-600 flex-shrink-0" />
              <div>
                <p className="font-medium text-gray-900">{report.name}</p>
                <p className="text-sm text-gray-600">{report.hospital} • {report.reportDate}</p>
                <p className="text-xs text-gray-400 mt-0.5">Uploaded {formatDateTime(report.uploadedAt)}</p>
                <span className="inline-block mt-2 bg-blue-100 text-blue-800 text-xs px-2 py-1 rounded font-medium">{report.reportType}</span>
              </div>
            </div>
            <div className="flex gap-2">
              <button onClick={() => patientAPI.downloadReport(report.id, report.name)} className="p-2 hover:bg-gray-200 rounded transition" title="Download">
                <Download className="w-4 h-4 text-gray-600" />
              </button>
              <button onClick={() => handleView(report.id)} className="p-2 hover:bg-gray-200 rounded transition" title="View">
                <Eye className="w-4 h-4 text-gray-600" />
              </button>
              <button onClick={() => handleDelete(report.id)} className="p-2 hover:bg-red-100 rounded transition" title="Delete">
                <Trash2 className="w-4 h-4 text-red-600" />
              </button>
            </div>
          </div>
          {viewError[report.id] && <p className="mt-2 text-xs text-red-600">{viewError[report.id]}</p>}

          {(!report.analysis || report.analysis.status === 'failed') && (
            <button
              onClick={() => handleAnalyze(report.id)}
              disabled={analyzingId === report.id}
              className="mt-3 flex items-center gap-2 text-xs font-medium text-purple-700 bg-purple-50 border border-purple-200 rounded-lg px-3 py-2 hover:bg-purple-100 transition disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              {analyzingId === report.id ? 'Reading report...' : report.analysis?.status === 'failed' ? 'Retry AI Analysis' : 'Analyze with AI'}
            </button>
          )}
          {analyzeError[report.id] && (
            <p className="mt-2 text-xs text-red-600">{analyzeError[report.id]}</p>
          )}
          {report.analysis?.status === 'done' && (
            <div className="mt-3 bg-purple-50 border border-purple-200 rounded-lg p-3">
              <p className="text-xs font-bold text-purple-700 flex items-center gap-1 mb-1">
                <Sparkles className="w-3.5 h-3.5" /> AI Summary
              </p>
              {report.analysis.diagnosis && (
                <p className="text-sm text-gray-800">
                  <span className="font-medium">Diagnosis:</span> {report.analysis.diagnosis}{' '}
                  <ConfidenceBadge level={report.analysis.confidence?.diagnosis} />
                </p>
              )}
              {report.analysis.medications.length > 0 && (
                <p className="text-sm text-gray-800">
                  <span className="font-medium">Medications:</span>{' '}
                  {report.analysis.medications.map((m) => `${m.name}${m.dose ? ` ${m.dose}` : ''}`).join(', ')}{' '}
                  <ConfidenceBadge level={report.analysis.confidence?.medications} />
                </p>
              )}
              {report.analysis.summary && <p className="text-xs text-gray-600 mt-1 italic">{report.analysis.summary}</p>}
              {['Medium', 'Low'].includes(report.analysis.confidence?.diagnosis) ||
              ['Medium', 'Low'].includes(report.analysis.confidence?.medications) ? (
                <p className="text-xs text-amber-700 mt-2 font-medium">
                  Possible extraction — please verify against the original document before relying on it.
                </p>
              ) : null}
              <p className="text-xs text-gray-500 mt-2">A hospital can use this suggestion when recording your visit — it isn't added to your record automatically.</p>
              {report.analysis.verifiedBy ? (
                <p className="text-xs text-green-700 mt-2 font-medium">
                  ✓ Verified by {report.analysis.verifiedBy}{report.analysis.verifiedAt ? ` on ${formatDateTime(report.analysis.verifiedAt)}` : ''}
                </p>
              ) : (
                <p className="text-xs text-gray-500 mt-2">Awaiting clinician verification from {report.hospital}.</p>
              )}
            </div>
          )}
          {report.analysis?.status === 'failed' && (
            <p className="mt-2 text-xs text-red-600">AI analysis failed: {report.analysis.error}</p>
          )}
        </div>
      ))}
    </div>
  );
}

function TimelineTab({ timeline }) {
  if (timeline.length === 0) {
    return (
      <div className="text-center py-8">
        <Calendar className="w-12 h-12 text-gray-300 mx-auto mb-2" />
        <p className="text-gray-600">No timeline events yet</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {timeline.map((event, idx) => (
        <div key={event.id} className="flex gap-4">
          <div className="flex flex-col items-center">
            <div className={`w-4 h-4 rounded-full border-4 border-white shadow ${event.source === 'report' ? 'bg-purple-600' : 'bg-blue-600'}`}></div>
            {idx < timeline.length - 1 && <div className="w-1 h-20 bg-blue-200"></div>}
          </div>
          <div className="pb-4 flex-1">
            <div className={`border rounded-lg p-4 ${event.source === 'report' ? 'bg-purple-50 border-purple-200' : 'bg-blue-50 border-blue-200'}`}>
              <div className="flex items-center justify-between">
                <p className={`text-sm font-bold uppercase ${event.source === 'report' ? 'text-purple-600' : 'text-blue-600'}`}>Year {event.year}</p>
                <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${event.source === 'report' ? 'bg-purple-100 text-purple-700' : 'bg-blue-100 text-blue-700'}`}>
                  {event.source === 'report' ? 'AI-read from report' : 'Hospital Visit'}
                </span>
              </div>
              <p className="font-bold text-lg text-gray-900 mt-1">{event.diagnosis}</p>
              <p className="text-sm text-gray-700 mt-1"><Hospital className="w-4 h-4 inline mr-2" />{event.hospital}</p>
              <p className="text-xs text-gray-600 mt-1"><Calendar className="w-3 h-3 inline mr-1" />{event.visitDate}</p>
              <p className="text-xs text-gray-400 mt-0.5">Recorded {formatDateTime(event.recordedAt)}</p>
              {event.details && <p className="text-xs text-gray-600 mt-2 italic">📊 {event.details}</p>}
              {!event.verified && (
                <p className="text-xs text-amber-700 mt-2 font-medium">AI-extracted — not yet clinician-verified.</p>
              )}
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

function AppointmentsTab() {
  const [appointments, setAppointments] = useState(null);
  const [error, setError] = useState('');
  const [cancelingId, setCancelingId] = useState(null);

  const load = async () => {
    try {
      setAppointments(await patientAPI.getAppointments());
    } catch (err) {
      setError(err.message || 'Could not load appointments');
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCancel = async (id) => {
    setCancelingId(id);
    try {
      await patientAPI.cancelAppointment(id);
      await load();
    } catch (err) {
      setError(err.message || 'Could not cancel appointment');
    } finally {
      setCancelingId(null);
    }
  };

  if (error) return <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3">{error}</div>;
  if (!appointments) return <p className="text-sm text-gray-500">Loading...</p>;

  const upcoming = appointments.filter((a) => a.status === 'scheduled');
  const history = appointments.filter((a) => a.status !== 'scheduled');

  const statusStyle = (status) => ({
    scheduled: 'bg-blue-100 text-blue-700',
    completed: 'bg-green-100 text-green-700',
    no_show: 'bg-amber-100 text-amber-700',
    cancelled: 'bg-gray-100 text-gray-600',
  }[status] || 'bg-gray-100 text-gray-600');

  const AppointmentCard = ({ a }) => (
    <div className="border rounded-lg p-4 bg-white">
      <div className="flex justify-between items-start gap-3">
        <div>
          <p className="font-medium text-gray-900">{a.doctorName} — {a.department}</p>
          <p className="text-sm text-gray-600">{a.hospitalName}</p>
          <p className="text-sm text-gray-700 mt-1">
            <Calendar className="w-3.5 h-3.5 inline mr-1" />{a.scheduledDate} at {a.scheduledTime.slice(0, 5)}
          </p>
          {a.reason && <p className="text-xs text-gray-500 mt-1">{a.reason}</p>}
        </div>
        <span className={`text-xs font-medium px-2 py-0.5 rounded-full capitalize whitespace-nowrap ${statusStyle(a.status)}`}>
          {a.status.replace('_', ' ')}
        </span>
      </div>
      {a.status === 'scheduled' && (
        <button
          onClick={() => handleCancel(a.id)}
          disabled={cancelingId === a.id}
          className="mt-3 text-xs font-medium text-red-700 hover:underline disabled:opacity-50"
        >
          {cancelingId === a.id ? 'Cancelling...' : 'Cancel appointment'}
        </button>
      )}
    </div>
  );

  return (
    <div className="space-y-8">
      <div>
        <h3 className="font-bold text-lg text-gray-900 mb-3">Upcoming</h3>
        {upcoming.length === 0 ? (
          <p className="text-sm text-gray-500">No upcoming appointments</p>
        ) : (
          <div className="space-y-3">{upcoming.map((a) => <AppointmentCard key={a.id} a={a} />)}</div>
        )}
      </div>
      <div>
        <h3 className="font-bold text-lg text-gray-900 mb-3">History</h3>
        {history.length === 0 ? (
          <p className="text-sm text-gray-500">No past appointments</p>
        ) : (
          <div className="space-y-3">{history.map((a) => <AppointmentCard key={a.id} a={a} />)}</div>
        )}
      </div>
    </div>
  );
}

function UploadTab({ onUploaded }) {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [formData, setFormData] = useState({
    reportType: 'Lab Report',
    hospital: '',
    reportDate: new Date().toISOString().split('T')[0],
  });

  const handleFileChange = (e) => {
    const selected = e.target.files?.[0];
    if (!selected) return;
    if (selected.size > 10 * 1024 * 1024) {
      setError('File too large. Max size: 10MB');
      return;
    }
    setError('');
    setFile(selected);
  };

  const handleUpload = async () => {
    if (!file) { setError('Please select a file'); return; }
    if (!formData.hospital) { setError('Please enter hospital name'); return; }

    setUploading(true);
    setError('');
    setSuccess('');
    try {
      const data = new FormData();
      data.append('file', file);
      data.append('reportType', formData.reportType);
      data.append('hospital', formData.hospital);
      data.append('reportDate', formData.reportDate);
      await patientAPI.uploadReport(data);
      setSuccess('Report uploaded successfully!');
      setFile(null);
      setFormData({ reportType: 'Lab Report', hospital: '', reportDate: new Date().toISOString().split('T')[0] });
      onUploaded();
    } catch (err) {
      setError(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div
        className="border-2 border-dashed border-blue-300 rounded-lg p-12 text-center hover:bg-blue-50 transition cursor-pointer"
        onClick={() => document.getElementById('fileInput')?.click()}
      >
        <Upload className="w-12 h-12 text-blue-600 mx-auto mb-3" />
        <p className="font-bold text-gray-900 mb-1">Drop your PDF here</p>
        <p className="text-sm text-gray-600 mb-2">or click to browse files</p>
        <p className="text-xs text-gray-500">Max 10MB (PDF, PNG, JPG)</p>
        <input id="fileInput" type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={handleFileChange} className="hidden" />
      </div>

      {file && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p className="text-sm font-medium text-gray-900">📄 {file.name} ({(file.size / 1024 / 1024).toFixed(2)}MB)</p>
        </div>
      )}

      {error && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3">{error}</div>}
      {success && <div className="bg-green-50 border border-green-200 text-green-800 text-sm rounded px-4 py-3">{success}</div>}

      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="block text-sm font-medium text-gray-900 mb-2">Report Type</label>
            <select
              value={formData.reportType}
              onChange={(e) => setFormData((p) => ({ ...p, reportType: e.target.value }))}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500"
            >
              <option>Lab Report</option>
              <option>Diagnostic</option>
              <option>Prescription</option>
              <option>Doctor Notes</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-900 mb-2">Hospital Name</label>
            <input
              type="text"
              placeholder="e.g., KIMS Hospital"
              value={formData.hospital}
              onChange={(e) => setFormData((p) => ({ ...p, hospital: e.target.value }))}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500"
            />
          </div>
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-900 mb-2">Report Date</label>
          <input
            type="date"
            value={formData.reportDate}
            onChange={(e) => setFormData((p) => ({ ...p, reportDate: e.target.value }))}
            className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-500"
          />
        </div>
        <button
          onClick={handleUpload}
          disabled={!file || uploading}
          className="w-full bg-blue-600 text-white font-medium py-2 px-4 rounded-lg hover:bg-blue-700 transition disabled:opacity-50 flex items-center justify-center gap-2"
        >
          <Upload className="w-4 h-4" />
          {uploading ? 'Uploading...' : 'Upload Report'}
        </button>
      </div>
    </div>
  );
}
