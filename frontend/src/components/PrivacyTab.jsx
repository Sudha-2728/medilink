import { History, ShieldCheck } from 'lucide-react';
import { useEffect, useState } from 'react';
import { patientAPI } from '../services/api';
import { formatDateTime } from '../utils/format';

const SCOPE_FIELDS = [
  { key: 'shareDiagnoses', label: 'Diagnoses' },
  { key: 'shareMedications', label: 'Medications' },
  { key: 'shareAllergies', label: 'Allergies' },
  { key: 'shareReports', label: 'Uploaded reports' },
  { key: 'shareFullHistory', label: 'History from other hospitals' },
];

export default function PrivacyTab() {
  const [consents, setConsents] = useState(null);
  const [auditLog, setAuditLog] = useState(null);
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const [c, a] = await Promise.all([patientAPI.getConsents(), patientAPI.getAuditLog()]);
      setConsents(c);
      setAuditLog(a);
    } catch (err) {
      setError(err.message || 'Could not load sharing settings');
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (error) return <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3">{error}</div>;
  if (!consents) return <p className="text-sm text-gray-500">Loading...</p>;

  return (
    <div className="space-y-8">
      <div>
        <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2 mb-1">
          <ShieldCheck className="w-5 h-5 text-blue-600" /> Sharing &amp; Privacy
        </h3>
        <p className="text-sm text-gray-600 mb-4">
          By default every hospital on the network can see your full history, for continuity of care. Restrict a
          hospital below if you'd rather it only see what it recorded itself, or nothing at all.
        </p>
        <div className="space-y-3">
          {consents.map((c) => (
            <HospitalConsentCard key={c.hospitalId} consent={c} onChanged={load} />
          ))}
        </div>
      </div>

      <div>
        <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2 mb-1">
          <History className="w-5 h-5 text-gray-600" /> Access Log
        </h3>
        <p className="text-sm text-gray-600 mb-4">Who has accessed or changed your records, most recent first.</p>
        {auditLog.length === 0 ? (
          <p className="text-sm text-gray-500">No access recorded yet.</p>
        ) : (
          <div className="divide-y border rounded-lg">
            {auditLog.map((entry) => (
              <div key={entry.id} className="px-4 py-3 flex justify-between items-center">
                <div>
                  <p className="text-sm text-gray-900">{entry.action}</p>
                  <p className="text-xs text-gray-500">{entry.actorLabel}</p>
                </div>
                <span className="text-xs text-gray-400 whitespace-nowrap ml-4">{formatDateTime(entry.createdAt)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function HospitalConsentCard({ consent, onChanged }) {
  const [scopes, setScopes] = useState(() =>
    Object.fromEntries(SCOPE_FIELDS.map((f) => [f.key, consent[f.key]]))
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const toggle = (key) => setScopes((prev) => ({ ...prev, [key]: !prev[key] }));

  const handleSave = async () => {
    setSaving(true);
    setError('');
    try {
      await patientAPI.setConsent(consent.hospitalId, scopes);
      onChanged();
    } catch (err) {
      setError(err.message || 'Could not save');
    } finally {
      setSaving(false);
    }
  };

  const handleReset = async () => {
    setSaving(true);
    setError('');
    try {
      await patientAPI.resetConsent(consent.hospitalId);
      onChanged();
    } catch (err) {
      setError(err.message || 'Could not reset');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className={`border rounded-lg p-4 ${consent.isExpired ? 'bg-red-50 border-red-200' : consent.isCustomized ? 'bg-yellow-50 border-yellow-200' : 'bg-white border-gray-200'}`}>
      <div className="flex items-center justify-between mb-3">
        <p className="font-medium text-gray-900">{consent.hospitalName}</p>
        {consent.isExpired && <span className="text-xs font-medium bg-red-100 text-red-700 px-2 py-0.5 rounded-full">Access expired - no data shared</span>}
        {!consent.isExpired && !consent.isCustomized && <span className="text-xs text-gray-400">Default (full access)</span>}
        {!consent.isExpired && consent.isCustomized && <span className="text-xs font-medium bg-yellow-100 text-yellow-700 px-2 py-0.5 rounded-full">Customized</span>}
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 mb-3">
        {SCOPE_FIELDS.map((f) => (
          <label key={f.key} className="flex items-center gap-2 text-sm text-gray-700">
            <input type="checkbox" checked={scopes[f.key]} onChange={() => toggle(f.key)} className="rounded" />
            {f.label}
          </label>
        ))}
      </div>
      {error && <p className="text-xs text-red-600 mb-2">{error}</p>}
      <div className="flex gap-2">
        <button onClick={handleSave} disabled={saving} className="text-xs bg-blue-600 text-white px-3 py-1.5 rounded-lg hover:bg-blue-700 transition disabled:opacity-50">
          Save
        </button>
        {consent.isCustomized && (
          <button onClick={handleReset} disabled={saving} className="text-xs bg-white border border-gray-300 text-gray-700 px-3 py-1.5 rounded-lg hover:bg-gray-50 transition disabled:opacity-50">
            Reset to default
          </button>
        )}
      </div>
    </div>
  );
}
