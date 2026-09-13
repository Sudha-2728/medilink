import { AlertTriangle, Brain, FileWarning, Pill, Sparkles } from 'lucide-react';
import { formatDateTime } from '../utils/format';

export default function IntelligenceBrief({ brief, hideMedications = false }) {
  if (!brief) return null;

  const hasAnything =
    brief.recentChanges.length > 0 ||
    brief.potentialConcerns.length > 0 ||
    brief.informationGaps.length > 0 ||
    (!hideMedications && brief.currentMedications.length > 0);

  if (!hasAnything) {
    return (
      <div className="bg-white border rounded-lg p-6">
        <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2 mb-1">
          <Brain className="w-5 h-5 text-indigo-600" /> Patient Intelligence Brief
        </h3>
        <p className="text-sm text-gray-500">No history on file yet to summarize.</p>
      </div>
    );
  }

  return (
    <div className="bg-white border rounded-lg p-6 space-y-5">
      <div className="flex items-center justify-between">
        <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2">
          <Brain className="w-5 h-5 text-indigo-600" /> Patient Intelligence Brief
        </h3>
        <span className="text-xs text-gray-400">Generated {formatDateTime(brief.generatedAt)}</span>
      </div>

      <div className="flex flex-wrap gap-4 text-xs text-gray-600">
        <span>{brief.recentVisitsCount} recorded event{brief.recentVisitsCount === 1 ? '' : 's'}</span>
        <span>{brief.hospitalsInvolved.length} hospital{brief.hospitalsInvolved.length === 1 ? '' : 's'} involved{brief.hospitalsInvolved.length ? `: ${brief.hospitalsInvolved.join(', ')}` : ''}</span>
      </div>

      {brief.potentialConcerns.length > 0 && (
        <Section
          icon={<AlertTriangle className="w-4 h-4" />}
          title="Potential Concerns"
          color="red"
        >
          {brief.potentialConcerns.map((c, idx) => (
            <FindingCard key={idx} description={c.description} evidence={c.evidence} color="red" footer={c.status} />
          ))}
        </Section>
      )}

      {!hideMedications && brief.currentMedications.length > 0 && (
        <Section icon={<Pill className="w-4 h-4" />} title="Current Medications" color="green">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {brief.currentMedications.map((m, idx) => (
              <div key={idx} className="bg-green-50 border border-green-200 rounded-lg px-3 py-2 text-sm">
                <span className="font-medium text-gray-900">{m.name}</span>
                {m.dose && <span className="text-gray-600"> — {m.dose}</span>}
                {m.frequency && <p className="text-xs text-gray-500">{m.frequency}</p>}
              </div>
            ))}
          </div>
        </Section>
      )}

      {brief.recentChanges.length > 0 && (
        <Section icon={<Sparkles className="w-4 h-4" />} title="Recent Changes" color="blue">
          {brief.recentChanges.map((c, idx) => (
            <FindingCard key={idx} description={c.description} evidence={c.evidence} color="blue" />
          ))}
        </Section>
      )}

      {brief.informationGaps.length > 0 && (
        <Section icon={<FileWarning className="w-4 h-4" />} title="Information Gaps" color="yellow">
          {brief.informationGaps.map((g, idx) => (
            <div key={idx} className="bg-yellow-50 border border-yellow-200 rounded-lg px-3 py-2 text-sm text-gray-700">
              {g.description}
            </div>
          ))}
        </Section>
      )}

      <p className="text-xs text-gray-400 border-t pt-3">
        This brief is generated from records already on file - it does not diagnose or recommend treatment.
        All findings require clinician verification before acting on them.
      </p>
    </div>
  );
}

function Section({ icon, title, color, children }) {
  const colorClasses = {
    red: 'text-red-700',
    blue: 'text-blue-700',
    green: 'text-green-700',
    yellow: 'text-yellow-700',
  };
  return (
    <div>
      <h4 className={`font-bold text-sm mb-2 flex items-center gap-2 ${colorClasses[color]}`}>
        {icon} {title}
      </h4>
      <div className="space-y-2">{children}</div>
    </div>
  );
}

function FindingCard({ description, evidence, color, footer }) {
  const colorClasses = {
    red: 'bg-red-50 border-red-200',
    blue: 'bg-blue-50 border-blue-200',
  };
  return (
    <div className={`border rounded-lg p-3 ${colorClasses[color]}`}>
      <p className="text-sm text-gray-800">{description}</p>
      {evidence?.length > 0 && (
        <div className="mt-2 space-y-1">
          {evidence.map((e, idx) => (
            <p key={idx} className="text-xs text-gray-500">
              📎 {e.label} — <span className="font-medium">{e.hospital}</span>, {e.date}
            </p>
          ))}
        </div>
      )}
      {footer && <p className="text-xs font-medium text-gray-600 mt-2">⚕️ {footer}</p>}
    </div>
  );
}
