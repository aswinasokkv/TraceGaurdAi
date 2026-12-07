import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Bot,
  Cpu,
  Gauge,
  Radio,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Users,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../services/api';

const PIE_COLORS = ['#10b981', '#f59e0b', '#f43f5e'];

export default function AdminDashboard({ user }) {
  const [overview, setOverview] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [wsStatus, setWsStatus] = useState('connecting');
  const [liveFeed, setLiveFeed] = useState([]);
  const [error, setError] = useState('');

  const fetchAll = useCallback(async () => {
    try {
      const [ov, sess] = await Promise.all([api.getAdminOverview(), api.getAdminSessions()]);
      setOverview(ov);
      setSessions(sess);
      setError('');
    } catch (err) {
      setError(err.message || 'Administrator authentication required.');
    }
  }, []);

  useEffect(() => {
    if (!user || user.role !== 'admin') return;
    fetchAll();
    const ws = api.openAdminWebSocket(
      (msg) => {
        setLiveFeed((prev) => [msg, ...prev].slice(0, 25));
        fetchAll();
      },
      setWsStatus
    );
    return () => ws?.close();
  }, [user, fetchAll]);

  if (!user || user.role !== 'admin') {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <ShieldAlert className="w-12 h-12 text-amber-400 mx-auto" />
        <h2 className="text-xl font-bold text-white">Administrator Access Required</h2>
        <p className="text-sm text-slate-400">Please sign in with an administrator account to view the Security Console.</p>
        <Link to="/login" className="inline-block px-5 py-2 rounded-lg bg-cyan-600 text-white text-sm">
          Sign In
        </Link>
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center text-rose-400 text-sm">{error}</div>
    );
  }

  if (!overview) {
    return (
      <div className="max-w-7xl mx-auto px-4 py-12 text-slate-400 text-sm">Loading live telemetry...</div>
    );
  }

  const s = overview.summary;
  const distData = [
    { name: 'Trusted Human', value: s.human_sessions },
    { name: 'Suspicious', value: s.suspicious_sessions },
    { name: 'Bot / Blocked', value: s.bot_sessions },
  ];

  const modalityData = [
    {
      name: 'Mouse BiLSTM',
      botProb: overview.modality_averages.mouse_bot_prob !== null ? Number((overview.modality_averages.mouse_bot_prob * 100).toFixed(1)) : 0,
    },
    {
      name: 'Keyboard RF',
      botProb: overview.modality_averages.keyboard_bot_prob !== null ? Number((overview.modality_averages.keyboard_bot_prob * 100).toFixed(1)) : 0,
    },
    {
      name: 'Browser+Session',
      botProb: overview.modality_averages.browser_bot_prob !== null ? Number((overview.modality_averages.browser_bot_prob * 100).toFixed(1)) : 0,
    },
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            TRACEGUARD Security Operations Console
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Real-time multimodal bot detection, trust scoring & active defence telemetry
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-slate-900 border border-slate-700 text-xs">
            <Radio
              className={`w-3.5 h-3.5 ${
                wsStatus === 'connected' ? 'text-emerald-400 animate-pulse' : 'text-amber-400'
              }`}
            />
            <span className="text-slate-300">Live WS: {wsStatus}</span>
          </div>
          <button
            onClick={fetchAll}
            className="px-3.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs text-slate-200 flex items-center gap-1.5 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
        <KpiCard icon={Users} label="Total Sessions" value={s.total_sessions} accent="cyan" />
        <KpiCard icon={ShieldCheck} label="Human Sessions" value={s.human_sessions} accent="emerald" />
        <KpiCard icon={Bot} label="Bot Sessions" value={s.bot_sessions} accent="rose" />
        <KpiCard icon={AlertTriangle} label="Suspicious" value={s.suspicious_sessions} accent="amber" />
        <KpiCard icon={Gauge} label="Live Trust Score" value={`${s.live_trust_score}`} accent="blue" />
        <KpiCard icon={Cpu} label="Inference Latency" value={`${s.average_inference_ms} ms`} accent="cyan" />
      </div>

      {/* Charts Row: Distribution + Modality Analysis */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wider">
            Human vs Bot Session Distribution
          </h3>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={distData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={55}
                  outerRadius={88}
                  paddingAngle={3}
                >
                  {distData.map((entry, idx) => (
                    <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f1f5f9' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="flex justify-center gap-6 text-xs text-slate-300">
            <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-emerald-500" />Human ({s.human_sessions})</span>
            <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-amber-500" />Suspicious ({s.suspicious_sessions})</span>
            <span className="flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-rose-500" />Bot ({s.bot_sessions})</span>
          </div>
        </div>

        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wider">
            Mean Modality Bot Risk Score (%)
          </h3>
          <p className="text-xs text-slate-400">
            Average bot risk emitted across Mouse BiLSTM, Keyboard RF, and Browser+Session models on observed sessions.
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={modalityData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} />
                <YAxis domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', color: '#f1f5f9' }}
                />
                <Bar dataKey="botProb" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Sessions & Live Alerts */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 glass-card rounded-2xl p-6 space-y-4 overflow-x-auto">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white uppercase tracking-wider">
              Monitored Visitor Sessions
            </h3>
            <span className="text-xs text-slate-400">Click a session for deep inspection</span>
          </div>
          <table className="w-full text-left text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 pr-3">Session ID</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Trust</th>
                <th className="py-2 pr-3">Bot Prob</th>
                <th className="py-2 pr-3">Risk Category</th>
                <th className="py-2">Obs</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {sessions.map((sess) => (
                <tr key={sess.session_id} className="hover:bg-slate-800/40">
                  <td className="py-2.5 pr-3 font-mono">
                    <Link to={`/admin/sessions/${sess.session_id}`} className="text-cyan-400 hover:underline">
                      {sess.session_id}
                    </Link>
                  </td>
                  <td className="py-2.5 pr-3">
                    <StatusPill status={sess.status} />
                  </td>
                  <td className="py-2.5 pr-3 font-semibold text-white">{sess.trust_score.toFixed(1)}</td>
                  <td className="py-2.5 pr-3 text-slate-300">{(sess.bot_probability * 100).toFixed(1)}%</td>
                  <td className="py-2.5 pr-3 text-slate-300">{sess.risk_category}</td>
                  <td className="py-2.5 text-slate-400">{sess.observation_count}</td>
                </tr>
              ))}
              {sessions.length === 0 && (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-slate-500">
                    No sessions recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="glass-card rounded-2xl p-6 space-y-4">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wider">
            Recent Security Alerts
          </h3>
          <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
            {overview.recent_alerts.map((al) => (
              <div key={al.id} className="p-3 rounded-xl bg-slate-900/80 border border-slate-800 text-xs space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-cyan-300">{al.event_type}</span>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                      al.severity === 'CRITICAL' || al.severity === 'HIGH'
                        ? 'bg-rose-500/20 text-rose-300'
                        : al.severity === 'MEDIUM'
                        ? 'bg-amber-500/20 text-amber-300'
                        : 'bg-slate-700 text-slate-300'
                    }`}
                  >
                    {al.severity}
                  </span>
                </div>
                <p className="text-slate-400 leading-snug">{al.description}</p>
                <div className="text-[10px] text-slate-500 font-mono">{al.session_id}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Real-time Detection Logs & Trained Model Performance */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="glass-card rounded-2xl p-6 space-y-4 overflow-x-auto">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wider flex items-center gap-2">
            <Activity className="w-4 h-4 text-cyan-400" />
            Real-Time Prediction Logs
          </h3>
          <table className="w-full text-left text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 pr-2">Session</th>
                <th className="py-2 pr-2">Trust</th>
                <th className="py-2 pr-2">Action</th>
                <th className="py-2 pr-2">Latency</th>
                <th className="py-2">Reason</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {overview.recent_predictions.slice(0, 12).map((p) => (
                <tr key={p.id}>
                  <td className="py-2 pr-2 font-mono text-cyan-300">{p.session_id}</td>
                  <td className="py-2 pr-2 font-semibold text-white">{p.trust_score}</td>
                  <td className="py-2 pr-2"><StatusPill status={p.security_action} /></td>
                  <td className="py-2 pr-2 text-slate-400">{p.inference_time_ms} ms</td>
                  <td className="py-2 text-slate-400 truncate max-w-[200px]" title={p.detection_reason}>
                    {p.detection_reason}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {liveFeed.length > 0 && (
            <div className="text-[11px] text-emerald-400 pt-1">
              Last WebSocket frame: {liveFeed[0].type} ({liveFeed[0].session_id})
            </div>
          )}
        </div>

        <div className="glass-card rounded-2xl p-6 space-y-4 overflow-x-auto">
          <h3 className="text-sm font-semibold text-white uppercase tracking-wider">
            Validated Model Performance (Held-Out Test)
          </h3>
          <table className="w-full text-left text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2 pr-2">Model</th>
                <th className="py-2 pr-2">Acc</th>
                <th className="py-2 pr-2">F1</th>
                <th className="py-2 pr-2">AUC</th>
                <th className="py-2 pr-2">FPR</th>
                <th className="py-2">FNR</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {overview.model_metrics.map((m) => (
                <tr key={m.model_name}>
                  <td className="py-2 pr-2 font-medium text-white">{m.model_name}</td>
                  <td className="py-2 pr-2 text-cyan-300">{(m.accuracy * 100).toFixed(1)}%</td>
                  <td className="py-2 pr-2 text-slate-300">{(m.f1_score * 100).toFixed(1)}%</td>
                  <td className="py-2 pr-2 text-emerald-300">{m.roc_auc.toFixed(3)}</td>
                  <td className="py-2 pr-2 text-slate-400">{(m.fpr * 100).toFixed(2)}%</td>
                  <td className="py-2 text-slate-400">{(m.fnr * 100).toFixed(2)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function KpiCard({ icon: Icon, label, value, accent }) {
  const colors = {
    cyan: 'text-cyan-400 bg-cyan-500/15 border-cyan-500/25',
    emerald: 'text-emerald-400 bg-emerald-500/15 border-emerald-500/25',
    rose: 'text-rose-400 bg-rose-500/15 border-rose-500/25',
    amber: 'text-amber-400 bg-amber-500/15 border-amber-500/25',
    blue: 'text-blue-400 bg-blue-500/15 border-blue-500/25',
  };
  return (
    <div className="glass-card rounded-2xl p-4 space-y-2">
      <div className={`w-9 h-9 rounded-xl border flex items-center justify-center ${colors[accent]}`}>
        <Icon className="w-4 h-4" />
      </div>
      <div className="text-2xl font-bold text-white">{value}</div>
      <div className="text-xs text-slate-400">{label}</div>
    </div>
  );
}

function StatusPill({ status }) {
  const s = String(status || '').toUpperCase();
  const cls =
    s === 'BLOCKED' || s === 'BLOCK'
      ? 'bg-rose-500/20 text-rose-300 border-rose-500/30'
      : s === 'CHALLENGED' || s === 'CHALLENGE' || s === 'MONITOR'
      ? 'bg-amber-500/20 text-amber-300 border-amber-500/30'
      : 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30';
  return (
    <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${cls}`}>
      {s}
    </span>
  );
}
