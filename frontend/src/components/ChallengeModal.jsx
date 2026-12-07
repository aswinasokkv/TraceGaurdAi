import React, { useRef, useState } from 'react';
import { ShieldAlert, CheckCircle2, MousePointerClick } from 'lucide-react';
import { api } from '../services/api';

export default function ChallengeModal({ open, onVerified, onBlocked }) {
  const [points, setPoints] = useState([]);
  const [clicks, setClicks] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const startRef = useRef(performance.now());

  if (!open) return null;

  const handleMove = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const t = Math.round((performance.now() - startRef.current) * 10) / 10;
    setPoints((prev) => {
      if (prev.length > 0 && t - prev[prev.length - 1].timestamp < 14) return prev;
      return [
        ...prev.slice(-140),
        {
          modality: 'mouse',
          event_type: 'mousemove',
          timestamp: t,
          x_position: Math.round(e.clientX - rect.left),
          y_position: Math.round(e.clientY - rect.top),
        },
      ];
    });
  };

  const handleTargetClick = () => {
    const t = Math.round((performance.now() - startRef.current) * 10) / 10;
    setClicks((c) => c + 1);
    setPoints((prev) => [
      ...prev,
      { modality: 'browser', event_type: 'button_click', timestamp: t, element_type: 'verify_target' },
    ]);
  };

  const handleSubmit = async () => {
    if (points.length < 15) {
      setError('Please move your cursor smoothly across the verification pad and click the checkpoint.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await api.verifySession(points);
      if (res.verified) {
        onVerified(res);
      } else {
        onBlocked(res);
      }
    } catch (err) {
      if (err.status === 403) {
        onBlocked(err.data);
      } else {
        setError(err.message || 'Verification failed');
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/55 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="bank-card max-w-lg w-full rounded-3xl p-6 space-y-4 border border-amber-200">
        <div className="flex items-start gap-3">
          <div className="p-2.5 rounded-2xl bg-amber-50 text-amber-600">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-900">Additional Behavioural Verification</h3>
            <p className="text-sm text-slate-600 mt-1">
              ApexTrust noticed unusual interaction cadence. Please move your cursor naturally across the pad below and click the verification beacon twice.
            </p>
          </div>
        </div>

        <div
          onMouseMove={handleMove}
          className="relative h-44 rounded-2xl bg-sky-50/80 border border-sky-200 flex items-center justify-center overflow-hidden select-none"
        >
          <div className="text-xs text-slate-500 pointer-events-none">
            Captured Samples: {points.length} | Checkpoints: {clicks}/2
          </div>
          <button
            type="button"
            onClick={handleTargetClick}
            className="absolute bottom-5 right-6 px-3.5 py-2 rounded-full bg-sky-500 hover:bg-sky-600 text-white text-xs font-semibold flex items-center gap-1.5 transition cursor-pointer shadow-sm"
          >
            <MousePointerClick className="w-4 h-4" />
            Click Beacon ({clicks})
          </button>
        </div>

        {error && <p className="text-xs text-rose-600">{error}</p>}

        <div className="flex justify-end gap-2">
          <button
            type="button"
            onClick={handleSubmit}
            disabled={submitting || clicks < 1}
            className="px-5 py-2.5 rounded-full bg-slate-950 text-white text-xs font-semibold disabled:opacity-50 flex items-center gap-1.5 cursor-pointer"
          >
            <CheckCircle2 className="w-4 h-4" />
            {submitting ? 'Verifying...' : 'Complete Verification'}
          </button>
        </div>
      </div>
    </div>
  );
}
