import { AlertTriangle, Building2, FileText, Lightbulb, Pill, Search, Stethoscope, User, X, ZoomIn, ZoomOut } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';

const TYPE_CONFIG = {
  patient: { color: '#1e3a8a', icon: User, label: 'Patient' },
  hospital: { color: '#2563eb', icon: Building2, label: 'Hospitals' },
  diagnosis: { color: '#dc2626', icon: Stethoscope, label: 'Conditions' },
  medication: { color: '#7c3aed', icon: Pill, label: 'Medications' },
  allergy: { color: '#ea580c', icon: AlertTriangle, label: 'Allergies' },
  encounter: { color: '#059669', icon: Stethoscope, label: 'Encounters' },
  report: { color: '#4f46e5', icon: FileText, label: 'Reports' },
};

const RING_ORDER = ['hospital', 'diagnosis', 'medication', 'allergy', 'encounter', 'report'];

function layoutNodes(nodes) {
  const byType = {};
  for (const n of nodes) {
    if (n.type === 'patient') continue;
    (byType[n.type] ||= []).push(n);
  }
  const types = RING_ORDER.filter((t) => byType[t]?.length);
  const sectorAngle = (2 * Math.PI) / Math.max(types.length, 1);
  const positions = { patient: { x: 0, y: 0 } };

  types.forEach((type, typeIdx) => {
    const items = byType[type];
    const startAngle = typeIdx * sectorAngle;
    items.forEach((node, i) => {
      const angle = startAngle + ((i + 0.5) / items.length) * sectorAngle * 0.9;
      const radius = 190 + (i % 2) * 70;
      positions[node.id] = { x: Math.cos(angle) * radius, y: Math.sin(angle) * radius };
    });
  });
  return positions;
}

export default function HealthKnowledgeGraph({ onLoad }) {
  const [graph, setGraph] = useState(null);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState(null);
  const [search, setSearch] = useState('');
  const [hiddenTypes, setHiddenTypes] = useState(new Set());
  const [view, setView] = useState({ scale: 1, x: 0, y: 0 });
  const dragRef = useRef(null);

  useEffect(() => {
    onLoad()
      .then(setGraph)
      .catch((err) => setError(err.message || 'Could not load health graph'));
  }, [onLoad]);

  const positions = useMemo(() => (graph ? layoutNodes(graph.nodes) : {}), [graph]);

  if (error) return <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3">{error}</div>;
  if (!graph) return <p className="text-sm text-gray-500">Loading health graph...</p>;

  const visibleNodes = graph.nodes.filter((n) => n.type === 'patient' || !hiddenTypes.has(n.type));
  const visibleIds = new Set(visibleNodes.map((n) => n.id));
  const visibleEdges = graph.edges.filter((e) => visibleIds.has(e.source) && visibleIds.has(e.target));
  const searchLower = search.trim().toLowerCase();

  const toggleType = (type) => {
    setHiddenTypes((prev) => {
      const next = new Set(prev);
      next.has(type) ? next.delete(type) : next.add(type);
      return next;
    });
  };

  const handleWheel = (e) => {
    e.preventDefault();
    const delta = e.deltaY > 0 ? -0.1 : 0.1;
    setView((v) => ({ ...v, scale: Math.min(2.5, Math.max(0.4, v.scale + delta)) }));
  };

  const handleMouseDown = (e) => {
    dragRef.current = { startX: e.clientX, startY: e.clientY, origX: view.x, origY: view.y };
  };
  const handleMouseMove = (e) => {
    if (!dragRef.current) return;
    const dx = e.clientX - dragRef.current.startX;
    const dy = e.clientY - dragRef.current.startY;
    setView((v) => ({ ...v, x: dragRef.current.origX + dx, y: dragRef.current.origY + dy }));
  };
  const handleMouseUp = () => { dragRef.current = null; };

  return (
    <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6">
      <h3 className="font-bold text-lg text-gray-900 mb-1">Health Knowledge Graph</h3>
      <p className="text-sm text-gray-500 mb-4">
        Structured relationships built from records already on file — click any node for its evidence.
      </p>

      {graph.insights.length > 0 && (
        <div className="mb-4 space-y-2">
          {graph.insights.map((insight, i) => (
            <div key={i} className="flex items-start gap-2 bg-indigo-50 border border-indigo-100 rounded-lg px-3 py-2 text-xs text-indigo-900">
              <Lightbulb className="w-3.5 h-3.5 mt-0.5 shrink-0 text-indigo-500" />
              {insight}
            </div>
          ))}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3 mb-3">
        <div className="relative flex-1 min-w-[180px]">
          <Search className="w-4 h-4 text-gray-400 absolute left-2.5 top-2.5" />
          <input
            placeholder="Search nodes..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-8 pr-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500"
          />
        </div>
        {RING_ORDER.filter((t) => graph.nodes.some((n) => n.type === t)).map((type) => {
          const cfg = TYPE_CONFIG[type];
          const active = !hiddenTypes.has(type);
          return (
            <button
              key={type}
              onClick={() => toggleType(type)}
              className={`text-xs font-medium px-2.5 py-1 rounded-full border transition ${
                active ? 'text-white' : 'bg-gray-50 text-gray-400 border-gray-200'
              }`}
              style={active ? { backgroundColor: cfg.color, borderColor: cfg.color } : {}}
            >
              {cfg.label}
            </button>
          );
        })}
        <div className="flex items-center gap-1 ml-auto">
          <button onClick={() => setView((v) => ({ ...v, scale: Math.min(2.5, v.scale + 0.2) }))} className="p-1.5 border border-gray-300 rounded hover:bg-gray-50">
            <ZoomIn className="w-3.5 h-3.5 text-gray-600" />
          </button>
          <button onClick={() => setView((v) => ({ ...v, scale: Math.max(0.4, v.scale - 0.2) }))} className="p-1.5 border border-gray-300 rounded hover:bg-gray-50">
            <ZoomOut className="w-3.5 h-3.5 text-gray-600" />
          </button>
          <button onClick={() => setView({ scale: 1, x: 0, y: 0 })} className="text-xs font-medium text-gray-500 hover:text-gray-800 px-2">
            Reset
          </button>
        </div>
      </div>

      <div className="flex gap-4">
        <div
          className="flex-1 border border-gray-200 rounded-lg overflow-hidden bg-gray-50 cursor-grab active:cursor-grabbing"
          style={{ height: 420 }}
          onWheel={handleWheel}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={handleMouseUp}
        >
          <svg viewBox="-260 -260 520 520" className="w-full h-full">
            <g transform={`translate(${view.x} ${view.y}) scale(${view.scale})`}>
              {visibleEdges.map((e, i) => {
                const s = positions[e.source];
                const t = positions[e.target];
                if (!s || !t) return null;
                return <line key={i} x1={s.x} y1={s.y} x2={t.x} y2={t.y} stroke="#e2e8f0" strokeWidth={1} />;
              })}
              {visibleNodes.map((n) => {
                const pos = positions[n.id] || { x: 0, y: 0 };
                const cfg = TYPE_CONFIG[n.type] || TYPE_CONFIG.encounter;
                const Icon = cfg.icon;
                const isPatient = n.type === 'patient';
                const matches = searchLower && n.label.toLowerCase().includes(searchLower);
                const dimmed = searchLower && !matches && !isPatient;
                const r = isPatient ? 26 : 18;
                return (
                  <g
                    key={n.id}
                    transform={`translate(${pos.x} ${pos.y})`}
                    onClick={() => setSelected(n)}
                    style={{ cursor: 'pointer', opacity: dimmed ? 0.25 : 1 }}
                  >
                    <circle
                      r={r}
                      fill={cfg.color}
                      stroke={matches ? '#facc15' : selected?.id === n.id ? '#111827' : 'white'}
                      strokeWidth={matches || selected?.id === n.id ? 3 : 2}
                    />
                    <foreignObject x={-9} y={-9} width={18} height={18} className="pointer-events-none">
                      <Icon className="w-[18px] h-[18px] text-white" />
                    </foreignObject>
                    <text y={r + 12} textAnchor="middle" fontSize={9} fill="#374151" className="pointer-events-none">
                      {n.label.length > 18 ? `${n.label.slice(0, 16)}…` : n.label}
                    </text>
                  </g>
                );
              })}
            </g>
          </svg>
        </div>

        {selected && <NodeDetailPanel node={selected} onClose={() => setSelected(null)} />}
      </div>
    </div>
  );
}

function NodeDetailPanel({ node, onClose }) {
  const cfg = TYPE_CONFIG[node.type] || TYPE_CONFIG.encounter;
  return (
    <div className="w-72 shrink-0 border border-gray-200 rounded-lg p-4 relative bg-white">
      <button onClick={onClose} className="absolute top-2 right-2 p-1 text-gray-400 hover:text-gray-700">
        <X className="w-4 h-4" />
      </button>
      <p className="text-xs font-medium uppercase tracking-wide" style={{ color: cfg.color }}>{cfg.label}</p>
      <p className="font-bold text-gray-900 mb-2">{node.label}</p>

      {node.type === 'medication' && node.meta?.current && (
        <>
          <p className="text-sm text-gray-700">Current: <span className="font-medium">{node.meta.current.dose} {node.meta.current.frequency}</span></p>
          {node.meta.doseChanged && <p className="text-xs text-amber-700 font-medium mt-1">Dose has changed over time</p>}
          <p className="text-xs font-medium text-gray-500 mt-3 mb-1">History</p>
          <div className="space-y-1">
            {node.meta.history.map((h, i) => (
              <p key={i} className="text-xs text-gray-600">{h.dose || '—'} {h.frequency ? `(${h.frequency})` : ''} — {h.hospital} — {h.date}</p>
            ))}
          </div>
        </>
      )}

      {node.type === 'diagnosis' && node.meta?.records && (
        <>
          <p className="text-xs text-gray-600 mb-2">Documented across {node.meta.hospitalCount} hospital{node.meta.hospitalCount === 1 ? '' : 's'}</p>
          <p className="text-xs font-medium text-gray-500 mb-1">Evidence</p>
          <div className="space-y-1">
            {node.meta.records.map((r, i) => (
              <p key={i} className="text-xs text-gray-600">
                {r.hospital} — {r.date} {r.source === 'report' && (r.verified ? <span className="text-green-600">(verified)</span> : <span className="text-amber-600">(unverified)</span>)}
              </p>
            ))}
          </div>
        </>
      )}

      {node.type === 'allergy' && (
        <>
          <p className="text-sm text-gray-700">Recorded at {node.meta?.hospital}</p>
          <p className="text-xs text-gray-500">{node.date}</p>
          {node.meta?.notes && <p className="text-xs text-gray-600 mt-2 italic">{node.meta.notes}</p>}
        </>
      )}

      {node.type === 'hospital' && <p className="text-sm text-gray-600">A hospital in this patient's care network.</p>}

      {node.type === 'encounter' && (
        <>
          <p className="text-sm text-gray-700">{node.meta?.doctor} — {node.meta?.department}</p>
          <p className="text-xs text-gray-500">{node.date}</p>
          {node.meta?.diagnosis && <p className="text-xs text-gray-600 mt-1">Diagnosis: {node.meta.diagnosis}</p>}
        </>
      )}

      {node.type === 'report' && (
        <>
          <p className="text-sm text-gray-700">{node.meta?.hospital}</p>
          <p className="text-xs text-gray-500">{node.date}</p>
          {node.meta?.diagnosis && <p className="text-xs text-gray-600 mt-1">AI-read: {node.meta.diagnosis}</p>}
          <p className="text-xs mt-1 font-medium" style={{ color: node.meta?.verified ? '#059669' : '#b45309' }}>
            {node.meta?.verified ? 'Clinician-verified' : 'Not yet clinician-verified'}
          </p>
        </>
      )}
    </div>
  );
}
