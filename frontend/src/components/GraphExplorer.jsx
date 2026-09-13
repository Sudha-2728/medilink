import { CalendarRange, Network, Search } from 'lucide-react';
import { useState } from 'react';

const typeColors = {
  diagnosis: 'bg-blue-100 text-blue-700',
  medication: 'bg-green-100 text-green-700',
  allergy: 'bg-red-100 text-red-700',
};

export default function GraphExplorer({ onFirstOccurrence, onEventsBetween }) {
  const [term, setTerm] = useState('');
  const [occurrenceResult, setOccurrenceResult] = useState(null);
  const [occurrenceError, setOccurrenceError] = useState('');
  const [searchingTerm, setSearchingTerm] = useState(false);

  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [betweenResults, setBetweenResults] = useState(null);
  const [betweenError, setBetweenError] = useState('');
  const [searchingRange, setSearchingRange] = useState(false);

  const handleFirstOccurrence = async (e) => {
    e.preventDefault();
    if (!term.trim()) return;
    setSearchingTerm(true);
    setOccurrenceError('');
    setOccurrenceResult(null);
    try {
      const result = await onFirstOccurrence(term.trim());
      setOccurrenceResult(result);
    } catch (err) {
      setOccurrenceError(err.message || 'Not found in this patient\'s records.');
    } finally {
      setSearchingTerm(false);
    }
  };

  const handleBetween = async (e) => {
    e.preventDefault();
    if (!start || !end) return;
    setSearchingRange(true);
    setBetweenError('');
    setBetweenResults(null);
    try {
      const results = await onEventsBetween(start, end);
      setBetweenResults(results);
    } catch (err) {
      setBetweenError(err.message || 'Could not load events for that range.');
    } finally {
      setSearchingRange(false);
    }
  };

  return (
    <div className="bg-white border rounded-lg p-6 space-y-6">
      <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2">
        <Network className="w-5 h-5 text-indigo-600" /> Patient Journey Lookup
      </h3>
      <p className="text-xs text-gray-500 -mt-3">
        Exact, non-AI lookups over this patient's recorded diagnoses, medications, and allergies.
      </p>

      <div>
        <p className="text-sm font-medium text-gray-800 mb-2">When was a condition or medication first recorded?</p>
        <form onSubmit={handleFirstOccurrence} className="flex gap-2">
          <input
            type="text"
            placeholder="e.g., diabetes, amlodipine, penicillin"
            value={term}
            onChange={(e) => setTerm(e.target.value)}
            className="flex-1 px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500"
          />
          <button type="submit" disabled={searchingTerm} className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm hover:bg-indigo-700 transition disabled:opacity-50 flex items-center gap-1">
            <Search className="w-3.5 h-3.5" /> Find
          </button>
        </form>
        {occurrenceError && <p className="text-xs text-red-600 mt-2">{occurrenceError}</p>}
        {occurrenceResult && (
          <div className="mt-2 bg-indigo-50 border border-indigo-200 rounded-lg p-3 text-sm">
            <span className={`inline-block text-xs font-medium px-2 py-0.5 rounded-full mr-2 ${typeColors[occurrenceResult.type] || 'bg-gray-100 text-gray-700'}`}>
              {occurrenceResult.type}
            </span>
            <span className="font-medium text-gray-900">{occurrenceResult.label}</span>
            <p className="text-xs text-gray-600 mt-1">First recorded {occurrenceResult.date} at {occurrenceResult.hospital}</p>
          </div>
        )}
      </div>

      <div>
        <p className="text-sm font-medium text-gray-800 mb-2">What happened between two dates?</p>
        <form onSubmit={handleBetween} className="flex flex-wrap gap-2 items-center">
          <input type="date" value={start} onChange={(e) => setStart(e.target.value)} required className="px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500" />
          <span className="text-gray-400 text-sm">to</span>
          <input type="date" value={end} onChange={(e) => setEnd(e.target.value)} required className="px-3 py-2 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-indigo-500" />
          <button type="submit" disabled={searchingRange} className="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm hover:bg-indigo-700 transition disabled:opacity-50 flex items-center gap-1">
            <CalendarRange className="w-3.5 h-3.5" /> Show
          </button>
        </form>
        {betweenError && <p className="text-xs text-red-600 mt-2">{betweenError}</p>}
        {betweenResults && (
          betweenResults.length === 0 ? (
            <p className="text-xs text-gray-500 mt-2">No diagnoses, medications, or allergies recorded in this range.</p>
          ) : (
            <div className="mt-2 space-y-1">
              {betweenResults.map((r, idx) => (
                <div key={idx} className="flex items-center gap-2 bg-gray-50 border border-gray-200 rounded px-3 py-1.5 text-sm">
                  <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${typeColors[r.type] || 'bg-gray-100 text-gray-700'}`}>{r.type}</span>
                  <span className="text-gray-800">{r.label}</span>
                  <span className="text-gray-400 text-xs ml-auto">{r.date} · {r.hospital}</span>
                </div>
              ))}
            </div>
          )
        )}
      </div>
    </div>
  );
}
