import React from 'react';
import { ShieldBan, Lock, RotateCw } from 'lucide-react';

export default function AccessRestricted({ sessionId, reason, trustScore }) {
  return (
    <div className="fixed inset-0 z-50 bg-white/95 backdrop-blur-md flex items-center justify-center px-4">
      <div className="bank-card max-w-xl w-full rounded-3xl p-8 text-center border border-rose-200 space-y-5 shadow-2xl">
        <div className="w-16 h-16 mx-auto rounded-2xl bg-rose-50 border border-rose-200 flex items-center justify-center">
          <ShieldBan className="w-8 h-8 text-rose-500" />
        </div>
        <div className="inline-block px-3 py-1 rounded-full bg-rose-50 border border-rose-200 text-rose-600 text-[11px] font-bold uppercase tracking-wider">
          ApexTrust Fraud Prevention Lock · Full Page Restricted
        </div>
        <h1 className="text-2xl font-bold text-slate-900">Banking Session Restricted — Automated Bot Blocked</h1>
        <p className="text-slate-600 text-sm leading-relaxed">
          Entire website access is blocked for this session because server-side TRACEGUARD AI confirmed non-human automated behaviour.
        </p>
        <div className="bg-slate-50 border border-slate-200 rounded-2xl p-4 text-left text-xs space-y-1.5 text-slate-700">
          <div>
            <span className="text-slate-400">Banking Session ID:</span>{' '}
            <span className="font-mono font-semibold text-sky-700">{sessionId || 'Active Session'}</span>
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
        <div className="rounded-xl bg-amber-50 border border-amber-200 p-3 text-xs text-amber-800 flex items-center justify-center gap-2">
          <RotateCw className="w-4 h-4 shrink-0" />
          <span>
            To regain access as a human visitor, <strong>refresh the browser page (F5 / Reload)</strong> to begin a new monitored session.
          </span>
        </div>
        <div className="flex items-center justify-center gap-2 text-xs text-slate-400">
          <Lock className="w-3.5 h-3.5" />
          <span>Blocked session {sessionId} remains logged in the SOC Security Console.</span>
        </div>
      </div>
    </div>
  );
}
