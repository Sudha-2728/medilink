import { Activity } from 'lucide-react';
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export default function HealthTrends({ series }) {
  if (!series || series.length === 0) {
    return (
      <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6">
        <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2 mb-1">
          <Activity className="w-5 h-5 text-indigo-600" /> Health Trends
        </h3>
        <p className="text-sm text-gray-500">
          No numeric readings (blood pressure, glucose, cholesterol, HbA1c, etc.) have been found in this
          patient's records yet.
        </p>
      </div>
    );
  }

  return (
    <div className="bg-white border border-gray-100 rounded-xl shadow-sm p-6 space-y-6">
      <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2">
        <Activity className="w-5 h-5 text-indigo-600" /> Health Trends
      </h3>
      <p className="text-xs text-gray-500 -mt-3">
        Readings shown in chronological order; spacing between points is not to real-world time scale, and gaps
        between visits are not filled in or estimated.
      </p>
      {series.map((s) => <TrendChart key={s.metric} series={s} />)}
    </div>
  );
}

function TrendChart({ series }) {
  const isBloodPressure = series.metric === 'blood_pressure';
  const data = series.points.map((p) => ({
    date: p.date,
    hospital: p.hospital,
    value: p.value,
    value2: p.value2,
  }));

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <h4 className="font-medium text-gray-900 text-sm">{series.label} <span className="text-gray-400">({series.unit})</span></h4>
        {series.points.length === 1 && <span className="text-xs text-gray-400">Only 1 reading on file</span>}
      </div>
      <div style={{ width: '100%', height: 220 }}>
        <ResponsiveContainer>
          <LineChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="date" type="category" tick={{ fontSize: 11 }} />
            <YAxis tick={{ fontSize: 11 }} domain={['auto', 'auto']} />
            <Tooltip content={<CustomTooltip isBloodPressure={isBloodPressure} unit={series.unit} />} />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" dataKey="value" name={isBloodPressure ? 'Systolic' : series.label} stroke="#4f46e5" strokeWidth={2} dot={{ r: 4 }} connectNulls />
            {isBloodPressure && (
              <Line type="monotone" dataKey="value2" name="Diastolic" stroke="#f97316" strokeWidth={2} dot={{ r: 4 }} connectNulls />
            )}
          </LineChart>
        </ResponsiveContainer>
      </div>
      {series.trendNote && <p className="text-xs text-gray-500 italic mt-1">{series.trendNote}</p>}
      <div className="mt-2 flex flex-wrap gap-2">
        {series.points.map((p, idx) => (
          <span key={idx} className="text-xs bg-gray-50 border border-gray-200 rounded px-2 py-1 text-gray-600">
            {p.date} · {p.hospital} · {p.value}{p.value2 ? `/${p.value2}` : ''} {series.unit}
          </span>
        ))}
      </div>
    </div>
  );
}

function CustomTooltip({ active, payload, isBloodPressure, unit }) {
  if (!active || !payload?.length) return null;
  const point = payload[0].payload;
  return (
    <div className="bg-white border border-gray-200 rounded-lg shadow-lg px-3 py-2 text-xs">
      <p className="font-medium text-gray-900">{point.date}</p>
      <p className="text-gray-600">{point.hospital}</p>
      <p className="text-gray-800 mt-1">
        {isBloodPressure ? `${point.value}/${point.value2} ${unit}` : `${point.value} ${unit}`}
      </p>
    </div>
  );
}
