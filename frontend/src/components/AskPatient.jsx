import { MessageCircleQuestion, Search, ShieldAlert } from 'lucide-react';
import { useState } from 'react';

const SUGGESTED_QUESTIONS = [
  'What medications changed recently?',
  'When was the earliest diagnosis recorded, and by which hospital?',
  'Are there any allergy-medication conflicts?',
];

export default function AskPatient({ onAsk }) {
  const [question, setQuestion] = useState('');
  const [asking, setAsking] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  const handleAsk = async (e, presetQuestion) => {
    e?.preventDefault();
    const q = presetQuestion || question;
    if (!q.trim()) return;
    setAsking(true);
    setError('');
    setResult(null);
    try {
      const r = await onAsk(q.trim());
      setResult(r);
      if (presetQuestion) setQuestion(presetQuestion);
    } catch (err) {
      setError(err.message || 'Could not get an answer');
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="bg-white border rounded-lg p-6 space-y-4">
      <h3 className="font-bold text-lg text-gray-900 flex items-center gap-2">
        <MessageCircleQuestion className="w-5 h-5 text-indigo-600" /> Ask About This Patient
      </h3>
      <p className="text-xs text-gray-500 -mt-2">
        Answers are generated strictly from records already in MediLink, with citations. If there isn't enough
        evidence, it will say so instead of guessing.
      </p>

      <form onSubmit={handleAsk} className="flex gap-2">
        <input
          type="text"
          placeholder="e.g., What medications changed in the last year?"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500"
        />
        <button
          type="submit"
          disabled={asking}
          className="bg-indigo-600 text-white px-6 py-2 rounded-lg hover:bg-indigo-700 transition disabled:opacity-50 flex items-center gap-2"
        >
          <Search className="w-4 h-4" />
          {asking ? 'Thinking...' : 'Ask'}
        </button>
      </form>

      <div className="flex flex-wrap gap-2">
        {SUGGESTED_QUESTIONS.map((q) => (
          <button
            key={q}
            onClick={(e) => handleAsk(e, q)}
            disabled={asking}
            className="text-xs bg-gray-100 text-gray-700 px-3 py-1.5 rounded-full hover:bg-gray-200 transition disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>

      {error && <div className="bg-red-50 border border-red-200 text-red-800 text-sm rounded px-4 py-3">{error}</div>}

      {result && (
        <div className={`border rounded-lg p-4 ${result.grounded ? 'bg-indigo-50 border-indigo-200' : 'bg-yellow-50 border-yellow-200'}`}>
          {!result.grounded && (
            <p className="text-xs font-medium text-yellow-700 flex items-center gap-1 mb-2">
              <ShieldAlert className="w-3.5 h-3.5" /> Not enough verified evidence to fully ground this answer
            </p>
          )}
          <p className="text-sm text-gray-800">{result.answer}</p>
          {result.warning && <p className="text-xs text-gray-500 italic mt-2">{result.warning}</p>}
          {result.evidence.length > 0 && (
            <div className="mt-3 pt-3 border-t border-indigo-200 space-y-1">
              <p className="text-xs font-medium text-gray-600 mb-1">Evidence:</p>
              {result.evidence.map((e) => (
                <p key={e.id} className="text-xs text-gray-500">
                  📎 [{e.id}] {e.hospital}, {e.date}
                </p>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
