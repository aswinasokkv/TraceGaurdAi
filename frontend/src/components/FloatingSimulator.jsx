import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  Bot,
  ChevronDown,
  ChevronUp,
  MousePointer2,
  Play,
  Square,
  UserCheck,
} from 'lucide-react';
import { api, getSessionCredentials, setSessionCredentials } from '../services/api';
import { behaviourTracker } from '../trackers/behaviourTracker';

const PROFILES = [
  { id: 'straight_line', label: 'Straight-Line Bot', kind: 'bot', user: 'bot_harvest_01', pass: 'AutoPass#99' },
  { id: 'bezier', label: 'Bezier Curve Bot', kind: 'bot', user: 'bezier_agent_7', pass: 'ScriptKey#42' },
  { id: 'random_jitter', label: 'Random Jitter Bot', kind: 'bot', user: 'jitter_bot_12', pass: 'NoisePass#11' },
  { id: 'automated_keyboard', label: 'Credential-Stuffing Bot', kind: 'bot', user: 'cred_stuff_402', pass: 'VaultSweep#1' },
  { id: 'rapid_click', label: 'Rapid Click Bot', kind: 'bot', user: 'rapid_click_9', pass: 'FastClick#88' },
  { id: 'human', label: 'Organic Human Customer', kind: 'human', user: 'analyst', pass: 'TraceGuardUser!2026' },
];

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function setReactInputValue(el, value) {
  if (!el) return;
  const proto = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value');
  proto?.set?.call(el, value);
  el.dispatchEvent(new Event('input', { bubbles: true }));
}

function randNormal() {
  const u = Math.max(1e-6, Math.random());
  const v = Math.random();
  return Math.sqrt(-2.0 * Math.log(u)) * Math.cos(2.0 * Math.PI * v);
}

function buildCursorSegment(profileId, from, to, steps, startTs) {
  const pts = [];
  let t = startTs;
  if (profileId === 'human') {
    let x = from.x;
    let y = from.y;
    let vx = 3.5;
    let vy = 1.5;
    for (let i = 0; i < steps; i++) {
      let dt = 14 + Math.random() * 10;
      if (i === Math.floor(steps * 0.35) || i === Math.floor(steps * 0.72)) {
        dt += 180 + Math.random() * 160;
      }
      t += dt;
      vx = 0.72 * vx + 0.045 * (to.x - x) + randNormal() * 2.8 + 1.6 * Math.sin(i * 0.15);
      vy = 0.72 * vy + 0.045 * (to.y - y) + randNormal() * 2.5 + 1.3 * Math.cos(i * 0.12);
      x += vx;
      y += vy;
      pts.push({
        modality: 'mouse',
        event_type: 'mousemove',
        timestamp: Math.round(t * 10) / 10,
        x_position: Math.round(x * 10) / 10,
        y_position: Math.round(y * 10) / 10,
      });
    }
  } else if (profileId === 'bezier') {
    const p1 = { x: from.x + (to.x - from.x) * 0.25 + 90, y: from.y - 95 };
    const p2 = { x: from.x + (to.x - from.x) * 0.75 - 80, y: to.y + 85 };
    for (let i = 0; i < steps; i++) {
      const u = i / Math.max(steps - 1, 1);
      const x = (1 - u) ** 3 * from.x + 3 * (1 - u) ** 2 * u * p1.x + 3 * (1 - u) * u ** 2 * p2.x + u ** 3 * to.x;
      const y = (1 - u) ** 3 * from.y + 3 * (1 - u) ** 2 * u * p1.y + 3 * (1 - u) * u ** 2 * p2.y + u ** 3 * to.y;
      t += 16.6;
      pts.push({
        modality: 'mouse',
        event_type: 'mousemove',
        timestamp: Math.round(t * 10) / 10,
        x_position: Math.round(x * 10) / 10,
        y_position: Math.round(y * 10) / 10,
      });
    }
  } else if (profileId === 'random_jitter') {
    for (let i = 0; i < steps; i++) {
      const u = i / Math.max(steps - 1, 1);
      t += 33.3;
      pts.push({
        modality: 'mouse',
        event_type: 'mousemove',
        timestamp: Math.round(t * 10) / 10,
        x_position: Math.round((from.x + (to.x - from.x) * u + (Math.random() - 0.5) * 12) * 10) / 10,
        y_position: Math.round((from.y + (to.y - from.y) * u + (Math.random() - 0.5) * 12) * 10) / 10,
      });
    }
  } else {
    for (let i = 0; i < steps; i++) {
      const u = i / Math.max(steps - 1, 1);
      t += 16.5;
      pts.push({
        modality: 'mouse',
        event_type: 'mousemove',
        timestamp: Math.round(t * 10) / 10,
        x_position: Math.round((from.x + (to.x - from.x) * u) * 10) / 10,
        y_position: Math.round((from.y + (to.y - from.y) * u) * 10) / 10,
      });
    }
  }
  return { pts, endTs: t };
}

function buildTypingEvents(profileId, text, startTs) {
  const events = [];
  let t = startTs;
  for (let i = 0; i < text.length; i++) {
    let iki = profileId === 'human' ? 130 + Math.random() * 210 : 160;
    if (profileId === 'human' && i === Math.floor(text.length / 2)) iki += 360 + Math.random() * 240;
    const hold = profileId === 'human' ? 70 + Math.random() * 95 : 65;
    t += iki;
    events.push({
      modality: 'keyboard',
      event_type: 'keydown',
      timestamp: Math.round(t * 10) / 10,
      key_interval: i > 0 ? Math.round(iki * 10) / 10 : null,
    });
    events.push({
      modality: 'keyboard',
      event_type: 'keyup',
      timestamp: Math.round((t + hold) * 10) / 10,
      key_hold_duration: Math.round(hold * 10) / 10,
    });
    t += hold;
  }
  return { events, endTs: t };
}

export default function FloatingSimulator({ sessionState }) {
  const navigate = useNavigate();
  const [minimized, setMinimized] = useState(false);
  const [selectedProfile, setSelectedProfile] = useState('straight_line');
  const [running, setRunning] = useState(false);
  const [stepText, setStepText] = useState('Ready to simulate on this page');
  const [cursor, setCursor] = useState(null);
  const [trail, setTrail] = useState([]);
  const cancelRef = useRef(false);

  useEffect(() => {
    return () => {
      cancelRef.current = true;
    };
  }, []);

  if (sessionState?.status === 'BLOCKED') {
    return null;
  }

  const animatePts = async (pts) => {
    const stride = Math.max(1, Math.floor(pts.length / 24));
    for (let i = 0; i < pts.length; i += stride) {
      if (cancelRef.current) return;
      const p = pts[i];
      setCursor({ x: p.x_position, y: p.y_position });
      setTrail((prev) => [...prev.slice(-55), { x: p.x_position, y: p.y_position }]);
      await sleep(22);
    }
  };

  const stopSimulation = () => {
    cancelRef.current = true;
    setRunning(false);
    setCursor(null);
    setTrail([]);
    setStepText('Simulation stopped');
  };

  const runOnPageSimulation = async () => {
    cancelRef.current = false;
    setRunning(true);
    setTrail([]);

    const meta = PROFILES.find((p) => p.id === selectedProfile) || PROFILES[0];
    const isHuman = meta.kind === 'human';

    try {
      behaviourTracker.setPaused(true);
      // Ensure fresh active session for this simulation run
      let { sessionId, sessionToken } = getSessionCredentials();
      if (!sessionId || !sessionToken) {
        const started = await api.startSession(true);
        setSessionCredentials(started.session_id, started.session_token);
      } else {
        await behaviourTracker.startFreshSession();
      }

      // 1. Navigate to Home Page & visibly scroll the real main page
      setStepText('1/4 · Navigating & scrolling main banking page...');
      navigate('/');
      await sleep(350);
      if (cancelRef.current) return;

      let ts = 100;
      const obs1 = [];
      const w = window.innerWidth;
      const h = window.innerHeight;
      const seg1 = buildCursorSegment(selectedProfile, { x: w * 0.25, y: h * 0.3 }, { x: w * 0.62, y: h * 0.55 }, 65, ts);
      ts = seg1.endTs;
      obs1.push(...seg1.pts);
      await animatePts(seg1.pts);
      if (cancelRef.current) return;

      // Scroll actual browser window down and back up
      const scrollStops = [360, 780, 1250, 1650, 900, 120];
      for (const yTarget of scrollStops) {
        if (cancelRef.current) return;
        window.scrollTo({ top: yTarget, behavior: 'smooth' });
        ts += isHuman ? 170 + Math.random() * 110 : 85;
        obs1.push({
          modality: 'browser',
          event_type: 'scroll',
          timestamp: Math.round(ts * 10) / 10,
          scroll_delta_y: yTarget,
          scroll_speed: isHuman ? 210 + Math.random() * 80 : 520,
        });
        await sleep(230);
      }

      // Observation #1 to backend
      const r1 = await api.sendBehaviourEvents(obs1, true);
      if (cancelRef.current) return;
      if (r1.prediction) {
        behaviourTracker.notify({ session_id: r1.session_id, status: r1.session_status, ...r1.prediction });
      }

      // 2. Navigate to Online Banking Login & enter details into the REAL form inputs
      setStepText('2/4 · Opening Online Banking & entering details...');
      navigate('/login');
      await sleep(400);
      if (cancelRef.current) return;

      const userInput = document.querySelector('input[type="text"]');
      const passInput = document.querySelector('input[type="password"]');
      const submitBtn = document.querySelector('button[type="submit"]');

      const uRect = userInput?.getBoundingClientRect() || { left: w * 0.45, top: h * 0.42, width: 200, height: 36 };
      const pRect = passInput?.getBoundingClientRect() || { left: w * 0.45, top: h * 0.52, width: 200, height: 36 };
      const bRect = submitBtn?.getBoundingClientRect() || { left: w * 0.45, top: h * 0.62, width: 200, height: 38 };

      const obs2 = [];
      const uTarget = { x: uRect.left + uRect.width * 0.5, y: uRect.top + uRect.height * 0.5 };
      const segU = buildCursorSegment(selectedProfile, { x: 80, y: 120 }, uTarget, 55, ts);
      ts = segU.endTs;
      obs2.push(...segU.pts);
      await animatePts(segU.pts);
      if (cancelRef.current) return;

      userInput?.focus();
      ts += 40;
      obs2.push({ modality: 'mouse', event_type: 'click', timestamp: Math.round(ts * 10) / 10, x_position: uTarget.x, y_position: uTarget.y });
      obs2.push({ modality: 'browser', event_type: 'form_interaction', timestamp: Math.round(ts * 10) / 10, element_type: 'input' });

      const kbU = buildTypingEvents(selectedProfile, meta.user, ts);
      ts = kbU.endTs;
      obs2.push(...kbU.events);
      for (let i = 1; i <= meta.user.length; i++) {
        if (cancelRef.current) return;
        setReactInputValue(userInput, meta.user.slice(0, i));
        await sleep(isHuman ? 55 + Math.random() * 45 : 28);
      }

      // Move to Password input & type visually
      const pTarget = { x: pRect.left + pRect.width * 0.5, y: pRect.top + pRect.height * 0.5 };
      const segP = buildCursorSegment(selectedProfile, uTarget, pTarget, 52, ts);
      ts = segP.endTs;
      obs2.push(...segP.pts);
      await animatePts(segP.pts);
      if (cancelRef.current) return;

      passInput?.focus();
      ts += 40;
      obs2.push({ modality: 'mouse', event_type: 'click', timestamp: Math.round(ts * 10) / 10, x_position: pTarget.x, y_position: pTarget.y });
      obs2.push({ modality: 'browser', event_type: 'form_interaction', timestamp: Math.round(ts * 10) / 10, element_type: 'input' });

      const kbP = buildTypingEvents(selectedProfile, meta.pass, ts);
      ts = kbP.endTs;
      obs2.push(...kbP.events);
      for (let i = 1; i <= meta.pass.length; i++) {
        if (cancelRef.current) return;
        setReactInputValue(passInput, meta.pass.slice(0, i));
        await sleep(isHuman ? 55 + Math.random() * 45 : 28);
      }

      if (selectedProfile === 'rapid_click') {
        for (let rc = 0; rc < 24; rc++) {
          ts += 55;
          obs2.push({ modality: 'mouse', event_type: 'click', timestamp: Math.round(ts * 10) / 10, x_position: bRect.left + 80, y_position: bRect.top + 18 });
          obs2.push({ modality: 'browser', event_type: 'button_click', timestamp: Math.round(ts * 10) / 10, element_type: 'button' });
        }
      }

      // Move cursor to Sign In button & evaluate Observation #2
      setStepText('3/4 · Submitting & evaluating behaviour with AI...');
      const bTarget = { x: bRect.left + bRect.width * 0.5, y: bRect.top + bRect.height * 0.5 };
      const segB = buildCursorSegment(selectedProfile, { x: 140, y: 220 }, bTarget, 60, ts);
      ts = segB.endTs;
      obs2.push(...segB.pts);
      await animatePts(segB.pts);
      if (cancelRef.current) return;

      ts += 40;
      obs2.push({ modality: 'mouse', event_type: 'click', timestamp: Math.round(ts * 10) / 10, x_position: bTarget.x, y_position: bTarget.y });
      obs2.push({ modality: 'browser', event_type: 'button_click', timestamp: Math.round(ts * 10) / 10, element_type: 'button' });

      const r2 = await api.sendBehaviourEvents(obs2, true);
      if (cancelRef.current) return;
      if (r2.prediction) {
        behaviourTracker.notify({
          session_id: r2.session_id,
          status: r2.session_status,
          ...r2.prediction,
        });
      }

      setStepText('4/4 · Accessing protected Bank Vault...');
      setCursor(null);
      setTrail([]);

      if (r2.session_status === 'BLOCKED') {
        setStepText(`BLOCKED (${r2.prediction?.trust_score} trust) — Page locked!`);
      } else {
        navigate('/resources');
        setStepText(`Verified Human (${r2.prediction?.trust_score} trust) — Bank Vault open!`);
      }
    } catch (err) {
      if (err.status === 403) {
        behaviourTracker.notify({
          status: 'BLOCKED',
          risk_category: 'HIGH_RISK',
          security_action: 'BLOCK',
        });
      } else {
        setStepText(err.message || 'Simulation interrupted');
      }
    } finally {
      behaviourTracker.setPaused(false);
      setRunning(false);
      setCursor(null);
      setTrail([]);
    }
  };

  return (
    <>
      {/* Full-viewport floating cursor trail during live on-page simulation */}
      {cursor && (
        <div className="fixed inset-0 pointer-events-none z-50">
          <svg className="w-full h-full">
            {trail.length > 1 && (
              <polyline
                fill="none"
                stroke={selectedProfile === 'human' ? '#10b981' : '#e11d48'}
                strokeWidth="2.5"
                strokeOpacity="0.75"
                points={trail.map((p) => `${p.x},${p.y}`).join(' ')}
              />
            )}
          </svg>
          <div
            className="absolute transition-transform duration-75"
            style={{ left: `${cursor.x}px`, top: `${cursor.y}px`, transform: 'translate(-4px, -4px)' }}
          >
            <div
              className={`w-7 h-7 rounded-full flex items-center justify-center shadow-lg ${
                selectedProfile === 'human'
                  ? 'bg-emerald-500/25 ring-2 ring-emerald-500 text-emerald-700'
                  : 'bg-rose-500/25 ring-2 ring-rose-500 text-rose-700'
              }`}
            >
              <MousePointer2 className="w-4 h-4" />
            </div>
          </div>
        </div>
      )}

      {/* Floating Simulation Control Dock (Bottom-Right) */}
      <div className="fixed bottom-4 right-4 z-40 w-80 rounded-2xl bg-white/95 backdrop-blur-md border border-sky-200 shadow-2xl text-slate-900 overflow-hidden">
        <div className="px-4 py-2.5 bg-gradient-to-r from-[#0284c7] to-[#0ea5e9] text-white flex items-center justify-between">
          <div className="flex items-center gap-2 text-xs font-bold">
            <Activity className="w-4 h-4" />
            Live Bot vs Human Simulator
          </div>
          <button
            type="button"
            onClick={() => setMinimized((m) => !m)}
            className="p-1 rounded hover:bg-white/20 cursor-pointer"
            aria-label="Toggle Simulator"
          >
            {minimized ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
          </button>
        </div>

        {!minimized && (
          <div className="p-3.5 space-y-3">
            <div className="flex items-center justify-between text-[11px]">
              <span className="text-slate-500">Current Trust Score:</span>
              <span className="font-bold text-slate-900">
                {sessionState?.trust_score !== undefined ? `${Number(sessionState.trust_score).toFixed(1)} / 100` : '85.0 / 100'}
              </span>
            </div>

            <div className="space-y-1">
              <label className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                Select Behaviour Profile
              </label>
              <select
                disabled={running}
                value={selectedProfile}
                onChange={(e) => setSelectedProfile(e.target.value)}
                className="w-full px-2.5 py-1.5 rounded-xl bg-slate-50 border border-slate-200 text-xs font-medium text-slate-800 focus:outline-none focus:border-sky-500"
              >
                {PROFILES.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.kind === 'bot' ? '🤖' : '🧑'} {p.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="text-[11px] text-sky-700 bg-sky-50 border border-sky-100 rounded-xl px-2.5 py-2 leading-snug">
              {stepText}
            </div>

            <div className="flex gap-2">
              <button
                type="button"
                disabled={running}
                onClick={runOnPageSimulation}
                className="flex-1 py-2 rounded-full bg-slate-950 hover:bg-slate-800 text-white text-xs font-semibold flex items-center justify-center gap-1.5 disabled:opacity-50 cursor-pointer"
              >
                {selectedProfile === 'human' ? <UserCheck className="w-3.5 h-3.5" /> : <Bot className="w-3.5 h-3.5" />}
                {running ? 'Simulating...' : 'Play on Page'}
              </button>
              {running && (
                <button
                  type="button"
                  onClick={stopSimulation}
                  className="px-3 py-2 rounded-full bg-rose-600 text-white text-xs font-semibold flex items-center gap-1 cursor-pointer"
                >
                  <Square className="w-3 h-3" />
                  Stop
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </>
  );
}
