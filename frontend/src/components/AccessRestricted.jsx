import React, { useEffect, useState } from 'react';
import { ShieldBan, Lock, Clock } from 'lucide-react';
import {
  BLOCK_COOLDOWN_MS,
  clearBlockCooldown,
  getBlockCooldown,
} from '../trackers/behaviourTracker';
import { clearSessionCredentials } from '../services/api';

export default function AccessRestricted({ sessionId, reason, trustScore, blockUntil }) {
  const [remainingMs, setRemainingMs] = useState(() => {
    const cd = getBlockCooldown();
    const target = blockUntil || cd.until || Date.now() + BLOCK_COOLDOWN_MS;
    return Math.max(0, target - Date.now());
  });

  useEffect(() => {
    const cd = getBlockCooldown();
    const target = blockUntil || cd.until || Date.now() + BLOCK_COOLDOWN_MS;
    const iv = window.setInterval(() => {
      const rem = Math.max(0, target - Date.now());
      setRemainingMs(rem);
      if (rem <= 0) {
        window.clearInterval(iv);
      }
    }, 250);
    return () => window.clearInterval(iv);
  }, [blockUntil]);

  const remainingSec = Math.ceil(remainingMs / 1000);
  const ready = remainingMs <= 0;

  const handleRetry = () => {
    clearBlockCooldown();
    clearSessionCredentials();
    window.location.replace('/');
  };

  return (
    <div className="fixed inset-0 z-50 bg-[#f3f4f6]/95 dark:bg-[#0b0f0d]/95 backdrop-blur-md flex items-center justify-center px-4">
      <div className="bank-card max-w-xl w-full rounded-[28px] p-8 text-center border border-rose-200 space-y-5 shadow-2xl">
        <div className="w-16 h-16 mx-auto rounded-2xl bg-rose-50 border border-rose-200 flex items-center justify-center animate-gentle-pulse">
          <ShieldBan className="w-8 h-8 text-rose-500" />
        </div>
        <div className="inline-block px-3 py-1 rounded-full bg-rose-50 border border-rose-200 text-rose-600 text-[11px] font-bold uppercase tracking-wider">
          TRACEGUARD Active Defence · Bot Detected
        </div>
        <h1 className="text-2xl font-bold text-slate-900">Banking Session Restricted — Automated Bot Blocked</h1>
        <p className="text-slate-600 text-sm leading-relaxed">
          Server-side TRACEGUARD AI confirmed automated bot behaviour. Access is temporarily locked during the security cooldown period.
        </p>
        <div className="bg-slate-50 border border-slate-200 rounded-2xl p-4 text-left text-xs space-y-1.5 text-slate-700">
          <div>
            <span className="text-slate-400">Session ID:</span>{' '}
            <span className="font-mono font-semibold text-[#103b1d]">{sessionId || 'Active Session'}</span>
          </div>
          {trustScore !== undefined && (
            <div>
              <span className="text-slate-400">Live Trust Score:</span>{' '}
              <span className="text-rose-600 font-bold">{Number(trustScore).toFixed(1)} / 100</span>
            </div>
          )}
          <div>
            <span className="text-slate-400">Security Trigger:</span>{' '}
            {reason || 'Automated non-human behavioural signature detected'}
          </div>
        </div>

        <div className="rounded-2xl bg-amber-50 border border-amber-200 p-3.5 text-xs text-amber-900 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 shrink-0" />
            <span>{ready ? 'Cooldown complete — ready to resume' : 'Security cooldown active'}</span>
          </div>
          <span className="font-bold tabular-nums">{ready ? '0s' : `${remainingSec}s`}</span>
        </div>

        <button
          type="button"
          disabled={!ready}
          onClick={handleRetry}
          className="w-full py-3 rounded-full bg-[#103b1d] text-white text-xs font-bold disabled:opacity-45 cursor-pointer disabled:cursor-not-allowed"
        >
          {ready ? 'Return to Banking Portal' : `Locked — Wait ${remainingSec}s to Retry`}
        </button>

        <div className="flex items-center justify-center gap-2 text-xs text-slate-400">
          <Lock className="w-3.5 h-3.5" />
          <span>Blocked session {sessionId} remains logged in the SOC Security Console.</span>
        </div>
      </div>
    </div>
  );
}
