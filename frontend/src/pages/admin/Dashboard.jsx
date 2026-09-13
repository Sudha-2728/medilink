import { BarChart3, FileCheck, LayoutDashboard, Settings as SettingsIcon, Sparkles, Users } from 'lucide-react';
import { useEffect, useState } from 'react';
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import DashboardShell from '../../components/layout/DashboardShell';
import Sidebar from '../../components/layout/Sidebar';
import NotificationBell from '../../components/NotificationBell';
import StatCard from '../../components/StatCard';
import { useAuth } from '../../hooks/useAuth';
import { accountAPI, adminAPI } from '../../services/api';

const NAV_ITEMS = [
  { key: 'overview', label: 'Dashboard', icon: LayoutDashboard },
  { key: 'patients', label: 'Patients', icon: Users },
  { key: 'hospitals', label: 'Hospital Network', icon: BarChart3 },
  { key: 'reports', label: 'Reports', icon: FileCheck },
  { key: 'analytics', label: 'Analytics', icon: BarChart3 },
  { key: 'settings', label: 'Settings', icon: SettingsIcon },
];

const TAB_TITLES = {
  overview: ['Dashboard', 'Platform-wide system health'],
  patients: ['Patients', 'Everyone registered on MediLink'],
  hospitals: ['Hospital Network', 'Provisioned hospitals and staff'],
  reports: ['Reports', 'AI analysis processing status'],
  analytics: ['Analytics', 'Growth across patients, reports, hospitals'],
  settings: ['Settings', 'Platform configuration'],
};

export default function AdminDashboard() {
  const { logout } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const [stats, setStats] = useState(null);
  const [patients, setPatients] = useState([]);
  const [hospitals, setHospitals] = useState([]);
  const [reportsStatus, setReportsStatus] = useState(null);
  const [analytics, setAnalytics] = useState([]);

  const loadAll = async () => {
    const [s, p, h, r, a] = await Promise.all([
      adminAPI.getStats(),
      adminAPI.getPatients(),
      adminAPI.getHospitals(),
      adminAPI.getReportsStatus(),
      adminAPI.getAnalytics(),
    ]);
    setStats(s);
    setPatients(p);
    setHospitals(h);
    setReportsStatus(r);
    setAnalytics(a);
  };

  useEffect(() => {
    loadAll();
  }, []);

  const [title, subtitle] = TAB_TITLES[activeTab];

  return (
    <DashboardShell
      sidebar={
        <Sidebar
          subtitle="Platform Admin"
          navItems={NAV_ITEMS}
          activeTab={activeTab}
          onTabChange={setActiveTab}
          onLogout={logout}
        />
      }
      pageTitle={title}
      pageSubtitle={subtitle}
      headerRight={<NotificationBell />}
    >
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard label="Total Patients" value={stats.totalPatients} icon={<Users className="w-6 h-6" />} color="blue" />
          <StatCard label="Registered Hospitals" value={stats.totalHospitals} icon={<BarChart3 className="w-6 h-6" />} color="green" />
          <StatCard label="Reports Analyzed" value={stats.totalReports} icon={<FileCheck className="w-6 h-6" />} color="purple" />
          <StatCard label="System Load" value={`${stats.systemLoadPercent}%`} icon={<LayoutDashboard className="w-6 h-6" />} color="orange" />
        </div>
      )}

      <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6">
        {activeTab === 'overview' && stats && <OverviewTab stats={stats} />}
        {activeTab === 'patients' && <PatientsTab patients={patients} />}
        {activeTab === 'hospitals' && <HospitalsTab hospitals={hospitals} onProvisioned={loadAll} />}
        {activeTab === 'reports' && reportsStatus && <ReportsTab reportsStatus={reportsStatus} />}
        {activeTab === 'analytics' && <AnalyticsTab data={analytics} />}
        {activeTab === 'settings' && <SettingsTab />}
      </div>
    </DashboardShell>
  );
}

function OverviewTab({ stats }) {
  return (
    <div className="space-y-4">
      <h3 className="font-bold text-lg text-gray-900">System Health</h3>
      <MetricBar label="API Response Time" value={`${stats.apiResponseTimeMs}ms`} percent={45} color="bg-green-600" />
      <MetricBar label="Database Load" value={`${stats.databaseLoadPercent}%`} percent={stats.databaseLoadPercent} color="bg-orange-600" />
      <MetricBar label="Storage Used" value={`${stats.storageUsedPercent}%`} percent={stats.storageUsedPercent} color="bg-blue-600" />
    </div>
  );
}

function MetricBar({ label, value, percent, color }) {
  return (
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <span className="text-sm font-medium">{label}</span>
        <span className="font-medium">{value}</span>
      </div>
      <div className="w-full bg-gray-200 rounded-full h-2">
        <div className={`${color} h-2 rounded-full`} style={{ width: `${percent}%` }}></div>
      </div>
    </div>
  );
}

function PatientsTab({ patients }) {
  const [search, setSearch] = useState('');

  const filtered = patients.filter((p) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return p.name.toLowerCase().includes(q) || p.ehrId.toLowerCase().includes(q) || p.email.toLowerCase().includes(q);
  });

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h3 className="font-bold text-lg text-gray-900">Registered Patients ({patients.length})</h3>
        <input
          type="text"
          placeholder="Search by name, EHR ID, or email"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="px-4 py-2 border border-gray-300 rounded-lg text-sm w-72 focus:ring-2 focus:ring-purple-500"
        />
      </div>

      <div className="bg-white border rounded-lg overflow-hidden">
        {filtered.length === 0 ? (
          <div className="px-6 py-8 text-center text-gray-600">
            {patients.length === 0 ? 'No patients registered yet' : 'No patients match your search'}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-left text-xs text-gray-600 uppercase">
                <tr>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">EHR ID</th>
                  <th className="px-4 py-3">Contact</th>
                  <th className="px-4 py-3">Age / Gender</th>
                  <th className="px-4 py-3">Blood Type</th>
                  <th className="px-4 py-3">Hospitals</th>
                  <th className="px-4 py-3">Reports</th>
                  <th className="px-4 py-3">Registered</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {filtered.map((p) => (
                  <tr key={p.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium text-gray-900">{p.name}</td>
                    <td className="px-4 py-3 font-mono text-xs">{p.ehrId}</td>
                    <td className="px-4 py-3">
                      <p className="text-gray-900">{p.email}</p>
                      <p className="text-xs text-gray-500">{p.phone || '—'}</p>
                    </td>
                    <td className="px-4 py-3">{p.age ?? '—'} {p.gender ? `• ${p.gender}` : ''}</td>
                    <td className="px-4 py-3">{p.bloodType || '—'}</td>
                    <td className="px-4 py-3">{p.hospitalsVisited}</td>
                    <td className="px-4 py-3">{p.reportsUploaded}</td>
                    <td className="px-4 py-3 text-xs text-gray-500">{new Date(p.registeredAt).toLocaleDateString()}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${p.isActive ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}>
                        {p.isActive ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

function HospitalsTab({ hospitals, onProvisioned }) {
  const [formData, setFormData] = useState({ name: '', location: '', staffEmail: '' });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [credentials, setCredentials] = useState(null);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((p) => ({ ...p, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const result = await adminAPI.provisionHospital(formData);
      setCredentials(result);
      setFormData({ name: '', location: '', staffEmail: '' });
      onProvisioned();
    } catch (err) {
      setError(err.message || 'Provisioning failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white border rounded-lg p-6">
        <h3 className="font-bold text-lg text-gray-900 mb-4">Provision New Hospital</h3>
        {error && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3 mb-3">{error}</div>}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">Hospital Name</label>
              <input type="text" name="name" placeholder="e.g., Apollo Hospital" value={formData.name} onChange={handleChange} required className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">Location</label>
              <input type="text" name="location" placeholder="e.g., Hyderabad" value={formData.location} onChange={handleChange} required className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-900 mb-2">Staff Login Email</label>
              <input type="email" name="staffEmail" placeholder="authority@hospital.com" value={formData.staffEmail} onChange={handleChange} required className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500" />
            </div>
          </div>
          <button type="submit" disabled={loading} className="bg-purple-600 text-white font-medium py-2 px-6 rounded-lg hover:bg-purple-700 transition disabled:opacity-50">
            {loading ? 'Provisioning...' : 'Provision Hospital'}
          </button>
        </form>
      </div>

      {credentials && (
        <div className="bg-green-50 border border-green-200 text-green-800 text-sm rounded-lg px-4 py-3 space-y-1">
          <p>✓ Hospital provisioned! ID: <span className="font-mono font-bold">{credentials.hospitalCode}</span></p>
          <p>Login email: <span className="font-mono">{credentials.staffEmail}</span></p>
          <p>Temporary password: <span className="font-mono font-bold">{credentials.staffPassword}</span> (share securely, shown once)</p>
        </div>
      )}

      <div className="bg-white border rounded-lg overflow-hidden">
        <div className="px-6 py-4 border-b bg-gray-50"><h3 className="font-bold text-gray-900">Registered Hospitals</h3></div>
        {hospitals.length === 0 ? (
          <div className="px-6 py-8 text-center text-gray-600">No hospitals registered yet</div>
        ) : (
          <div className="divide-y">
            {hospitals.map((hospital) => (
              <div key={hospital.id} className="px-6 py-4 hover:bg-gray-50">
                <div className="flex justify-between items-start">
                  <div>
                    <p className="font-bold text-gray-900">{hospital.name}</p>
                    <p className="text-sm text-gray-600">{hospital.location}</p>
                    <p className="text-xs text-gray-500 mt-1">ID: {hospital.hospitalCode} • Patients: {hospital.patients}</p>
                  </div>
                  <span className={`inline-block text-xs font-medium px-3 py-1 rounded-full ${hospital.isActive ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}`}>
                    {hospital.isActive ? 'Active' : 'Pending'}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function ReportsTab({ reportsStatus }) {
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 text-center">
        <p className="text-2xl font-bold text-blue-600">{reportsStatus.processed}</p>
        <p className="text-xs text-gray-600 mt-1">Processed</p>
      </div>
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 text-center">
        <p className="text-2xl font-bold text-yellow-600">{reportsStatus.inProgress}</p>
        <p className="text-xs text-gray-600 mt-1">In Progress</p>
      </div>
      <div className="bg-green-50 border border-green-200 rounded-lg p-4 text-center">
        <p className="text-2xl font-bold text-green-600">{reportsStatus.successful}</p>
        <p className="text-xs text-gray-600 mt-1">Successful</p>
      </div>
      <div className="bg-red-50 border border-red-200 rounded-lg p-4 text-center">
        <p className="text-2xl font-bold text-red-600">{reportsStatus.failed}</p>
        <p className="text-xs text-gray-600 mt-1">Failed</p>
      </div>
    </div>
  );
}

function SettingsTab() {
  const [status, setStatus] = useState(null);
  const [apiKey, setApiKey] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadStatus = async () => {
    const result = await adminAPI.getGeminiKeyStatus();
    setStatus(result);
  };

  useEffect(() => {
    loadStatus();
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    setSaving(true);
    try {
      await adminAPI.setGeminiKey(apiKey.trim());
      setApiKey('');
      setSuccess('Gemini API key saved.');
      loadStatus();
    } catch (err) {
      setError(err.message || 'Could not save the key');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="max-w-xl space-y-6">
      <div className="bg-white border rounded-lg p-6">
        <h3 className="font-bold text-lg text-gray-900 mb-1 flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-purple-600" /> AI Report Reading (Gemini)
        </h3>
        <p className="text-sm text-gray-600 mb-4">
          Lets patients ask AI to read an uploaded report and suggest a diagnosis/medications,
          which hospital staff can then use when recording a visit. Get a free key at{' '}
          <span className="font-mono text-xs">aistudio.google.com/apikey</span>.
        </p>

        {status && (
          <div className={`text-sm rounded-lg px-4 py-3 mb-4 ${status.isSet ? 'bg-green-50 border border-green-200 text-green-800' : 'bg-yellow-50 border border-yellow-200 text-yellow-800'}`}>
            {status.isSet
              ? `Current key: ${status.maskedKey} (from ${status.source === 'database' ? 'Admin Settings' : '.env file'})`
              : 'No Gemini API key configured yet — AI report reading is disabled.'}
          </div>
        )}
        {error && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3 mb-3">{error}</div>}
        {success && <div className="bg-green-50 border border-green-200 text-green-800 text-sm rounded px-4 py-3 mb-3">{success}</div>}

        <form onSubmit={handleSave} className="space-y-3">
          <div>
            <label className="block text-sm font-medium text-gray-900 mb-2">
              {status?.isSet ? 'Replace with a new key' : 'Gemini API Key'}
            </label>
            <input
              type="password"
              placeholder="AIza..."
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              required
              minLength={10}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 font-mono text-sm"
            />
          </div>
          <button type="submit" disabled={saving} className="bg-purple-600 text-white font-medium py-2 px-6 rounded-lg hover:bg-purple-700 transition disabled:opacity-50">
            {saving ? 'Saving...' : 'Save Key'}
          </button>
        </form>
        <p className="text-xs text-gray-500 mt-3">
          If the key expires or hits its quota, just paste a new one here — no restart needed.
        </p>
      </div>

      <ChangePasswordCard />
    </div>
  );
}

function ChangePasswordCard() {
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccess('');
    if (newPassword !== confirmPassword) {
      setError('New passwords do not match');
      return;
    }
    setSaving(true);
    try {
      await accountAPI.changePassword(currentPassword, newPassword);
      setSuccess('Password changed.');
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err) {
      setError(err.message || 'Could not change password');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="bg-white border rounded-lg p-6">
      <h3 className="font-bold text-lg text-gray-900 mb-4">Change Password</h3>
      {error && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3 mb-3">{error}</div>}
      {success && <div className="bg-green-50 border border-green-200 text-green-800 text-sm rounded px-4 py-3 mb-3">{success}</div>}
      <form onSubmit={handleSubmit} className="space-y-3">
        <input
          type="password"
          placeholder="Current password"
          value={currentPassword}
          onChange={(e) => setCurrentPassword(e.target.value)}
          required
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500"
        />
        <input
          type="password"
          placeholder="New password (min 8 chars)"
          value={newPassword}
          onChange={(e) => setNewPassword(e.target.value)}
          required
          minLength={8}
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500"
        />
        <input
          type="password"
          placeholder="Confirm new password"
          value={confirmPassword}
          onChange={(e) => setConfirmPassword(e.target.value)}
          required
          minLength={8}
          className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500"
        />
        <button type="submit" disabled={saving} className="bg-gray-800 text-white font-medium py-2 px-6 rounded-lg hover:bg-gray-900 transition disabled:opacity-50">
          {saving ? 'Saving...' : 'Change Password'}
        </button>
      </form>
    </div>
  );
}

function AnalyticsTab({ data }) {
  return (
    <div style={{ width: '100%', height: 300 }}>
      <ResponsiveContainer>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="month" />
          <YAxis />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="patients" stroke="#3b82f6" name="Patients" />
          <Line type="monotone" dataKey="reports" stroke="#10b981" name="Reports" />
          <Line type="monotone" dataKey="hospitals" stroke="#f97316" name="Hospitals" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
