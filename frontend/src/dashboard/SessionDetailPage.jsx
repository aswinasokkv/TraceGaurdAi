import React, { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ShieldCheck, ShieldBan, RefreshCw } from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';

export default function SessionDetailPage() {
  const { sessionId } = useParams();
  const [detail, setDetail] = useState(null);
  const [reason, setReason] = useState('Verified legitimate user via security review');
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    try {
      const res = await api.getAdminSessionDetail(sessionId);
      setDetail(res);
      setError('');
    } catch (err) {
      setError(err.message || 'Failed to load session');
    }
  }, [sessionId]);

  useEffect(() => {
    load();
  }, [load]);

  const handleOverride = async (action) => {
    await api.overrideSession(sessionId, action, reason);
    load();
  };

  if (error) {
    return <div className="max-w-5xl mx-auto px-4 py-12 text-rose-400 text-sm">{error}</div>;
  }
  if (!detail) {
    return <div className="max-w-5xl mx-auto px-4 py-12 text-slate-400 text-sm">Loading session details...</div>;
  }

  const { session, event_counts, latest_features, predictions, security_events } = detail;
  const chartData = predictions.map((p, idx) => ({
    obs: `#${idx + 1}`,
    trust: p.trust_score,
    botPct: Number((p.bot_probability * 100).toFixed(1)),
  }));

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      <div className="flex items-center justify-between">
        <Link to="/admin" className="text-xs text-cyan-400 hover:underline flex items-center gap-1.5">
          <ArrowLeft className="w-4 h-4" />
          Back to Security Console
        </Link>
        <button
          onClick={load}
          className="px-3 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-xs text-slate-200 flex items-center gap-1.5 cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh
        </button>
      </div>

      {/* Session Header & Admin Override */}
      <div className="glass-card rounded-2xl p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="space-y-1.5">
          <div className="text-xs font-mono text-cyan-400">{session.session_id}</div>
          <h1 className="text-2xl font-bold text-white">
            Status: {session.status} · Trust Score: {session.trust_score.toFixed(1)}
          </h1>
          <p className="text-xs text-slate-400">
            Risk: {session.risk_category} · Bot Prob: {(session.bot_probability * 100).toFixed(1)}% ·
            Events: Mouse ({event_counts.mouse || 0}), Keyboard ({event_counts.keyboard || 0}), Browser ({event_counts.browser || 0})
          </p>
        </div>

        <div className="space-y-2 max-w-md w-full">
          <input
            type="text"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="Override audit reason"
            className="w-full px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
          />
          <div className="flex gap-2">
            <button
              onClick={() => handleOverride('RESET_TRUST')}
              className="flex-1 px-3 py-1.5 rounded-lg bg-emerald-600/80 hover:bg-emerald-500 text-white text-xs font-medium flex items-center justify-center gap-1 cursor-pointer"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              Admin Unblock & Reset
            </button>
            <button
              onClick={() => handleOverride('BLOCK')}
              className="flex-1 px-3 py-1.5 rounded-lg bg-rose-600/80 hover:bg-rose-500 text-white text-xs font-medium flex items-center justify-center gap-1 cursor-pointer"
            >
              <ShieldBan className="w-3.5 h-3.5" />
              Force Block
            </button>
          </div>
        </div>
      </div>

      {/* Trust Timeline Chart */}
      <div className="glass-card rounded-2xl p-6 space-y-4">
        <h3 className="text-sm font-semibold text-white uppercase tracking-wider">
          Trust Score & Bot Probability Timeline
        </h3>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="obs" stroke="#94a3b8" fontSize={12} />
              <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
              <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f1f5f9' }} />
              <Line type="monotone" dataKey="trust" name="Trust Score" stroke="#22d3ee" strokeWidth={2.5} />
              <Line type="monotone" dataKey="botPct" name="Bot Prob (%)" stroke="#f43f5e" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Extracted Behavioural Features */}
      <div className="grid md:grid-cols-2 gap-6">
        {['mouse', 'keyboard', 'browser', 'session'].map((mod) => (
          <div key={mod} className="glass-card rounded-2xl p-5 space-y-3">
            <h4 className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
              {mod} Extracted Features
            </h4>
            <div className="grid grid-cols-2 gap-2 text-xs">
              {Object.entries(latest_features[mod] || {}).map(([k, v]) => (
                <div key={k} className="bg-slate-900/70 rounded-lg px-2.5 py-1.5 flex justify-between">
                  <span className="text-slate-400 truncate mr-2">{k}</span>
                  <span className="font-mono text-slate-200">
                    {typeof v === 'number' ? v.toFixed(2) : String(v)}
                  </span>
                </div>
              ))}
              {!latest_features[mod] && (
                <div className="text-slate-500 col-span-2">No prediction feature snapshot recorded yet.</div>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Security Events */}
      <div className="glass-card rounded-2xl p-6 space-y-3">
        <h3 className="text-sm font-semibold text-white uppercase tracking-wider">Session Security Audit Log</h3>
        <div className="space-y-2 text-xs">
          {security_events.map((ev) => (
            <div key={ev.id} className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 flex justify-between gap-4">
              <div>
                <span className="font-semibold text-cyan-300 mr-2">{ev.event_type}</span>
                <span className="text-slate-300">{ev.description}</span>
              </div>
              <span className="text-slate-500 font-mono whitespace-nowrap">{ev.action_taken}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
