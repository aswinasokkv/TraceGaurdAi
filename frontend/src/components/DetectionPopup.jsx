import React, { useEffect, useRef, useState } from 'react';
import { Bot, ShieldCheck, X } from 'lucide-react';

export default function DetectionPopup({ sessionState }) {
  const [popup, setPopup] = useState(null);
  const lastShownKeyRef = useRef('');
  const hideTimerRef = useRef(null);

  useEffect(() => {
    const status = sessionState?.status;
    const action = sessionState?.security_action;
    const risk = sessionState?.risk_category;
    const reason = sessionState?.detection_reason || '';
    const trust = sessionState?.trust_score;
    const botProb = sessionState?.bot_probability;
    const obsId = sessionState?.prediction_seq || 0;
    const observed = sessionState?.modalities_observed;
    const hasObservedModality = observed
      ? Boolean(observed.mouse || observed.keyboard || observed.browser)
      : false;

    const isBot =
      status === 'BLOCKED' ||
      action === 'BLOCK' ||
      risk === 'HIGH_RISK' ||
      (typeof botProb === 'number' && botProb >= 0.65);

    const isHuman =
      !isBot &&
      !sessionState?.is_simulated_bot &&
      status === 'ACTIVE' &&
      (action === 'ALLOW' ||
        (trust !== undefined &&
          Number(trust) >= 55 &&
          (typeof botProb !== 'number' || botProb < 0.55))) &&
      (hasObservedModality || (reason && !reason.toLowerCase().includes('warm-up')));

    if (!isBot && !isHuman) return;

    const kind = isBot ? 'bot' : 'human';
    const key = kind === 'bot' ? `bot:${status}:${action}:${obsId}` : `human:${sessionState?.session_id}`;
    if (lastShownKeyRef.current === key) return;
    lastShownKeyRef.current = key;

    setPopup({
      kind,
      title: kind === 'bot' ? 'Bot Detected' : 'Human Detected',
      subtitle:
        kind === 'bot'
          ? status === 'BLOCKED' || action === 'BLOCK'
            ? 'Automated bot behaviour confirmed — session blocked.'
            : 'Automated bot pattern detected — session flagged.'
          : 'Natural human interaction verified in real time.',
      trustScore: trust,
      reason:
        reason ||
        (kind === 'bot'
          ? 'Non-human kinematic or timing signature'
          : 'Natural human multimodal dynamics observed'),
    });

    if (hideTimerRef.current) window.clearTimeout(hideTimerRef.current);
    hideTimerRef.current = window.setTimeout(() => {
      setPopup(null);
    }, kind === 'bot' ? 8000 : 5500);
  }, [sessionState]);

  useEffect(() => {
    return () => {
      if (hideTimerRef.current) window.clearTimeout(hideTimerRef.current);
    };
  }, []);

  if (!popup) return null;

  const isBot = popup.kind === 'bot';

  return (
    <div
      role="status"
      aria-live="polite"
      className={`animate-pop-in fixed top-20 right-4 z-[60] w-80 sm:w-96 rounded-[24px] border shadow-2xl backdrop-blur-md p-4 transition-all ${
        isBot
          ? 'bg-rose-950/95 border-rose-500/60 text-white'
          : 'bg-[#103b1d]/95 border-[#b4f15f]/60 text-white'
      }`}
    >
      <div className="flex items-start gap-3">
        <div
          className={`w-10 h-10 rounded-xl flex items-center justify-center shrink-0 border animate-gentle-pulse ${
            isBot
              ? 'bg-rose-500/20 border-rose-400/40 text-rose-300'
              : 'bg-[#b4f15f]/20 border-[#b4f15f]/50 text-[#b4f15f]'
          }`}
        >
          {isBot ? <Bot className="w-5 h-5" /> : <ShieldCheck className="w-5 h-5" />}
        </div>

        <div className="flex-1 min-w-0 space-y-1">
          <div className="flex items-center justify-between gap-2">
            <span
              className={`text-sm font-bold tracking-tight ${
                isBot ? 'text-rose-200' : 'text-[#b4f15f]'
              }`}
            >
              {popup.title}
            </span>
            <button
              type="button"
              onClick={() => setPopup(null)}
              aria-label="Dismiss detection notification"
              className="p-1 rounded-lg text-slate-300 hover:text-white hover:bg-white/10 cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <p className="text-xs text-slate-200 leading-snug">{popup.subtitle}</p>
          <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px]">
            {popup.trustScore !== undefined && (
              <span
                className={`px-2 py-0.5 rounded-full font-semibold ${
                  isBot
                    ? 'bg-rose-500/25 text-rose-200'
                    : 'bg-[#b4f15f]/20 text-[#b4f15f]'
                }`}
              >
                Trust: {Number(popup.trustScore).toFixed(1)} / 100
              </span>
            )}
            <span className="text-slate-300 truncate">{popup.reason}</span>
          </div>
        </div>
      </div>
    </div>
  );
}
