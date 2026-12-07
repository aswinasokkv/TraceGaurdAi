import React from 'react';
import { Shield, Cpu, Lock, Database, CheckCircle2 } from 'lucide-react';

export default function AboutPage() {
  const pillars = [
    {
      icon: Cpu,
      title: '1. Multimodal Banking Fraud AI',
      desc: 'Mouse movement trajectories are evaluated by a Bidirectional LSTM trained on 50-step kinematic sequences including 0.5-order Grünwald–Letnikov fractional derivatives. Keyboard cadence and browser flow are scored by calibrated Random Forests and Isolation Forests.',
    },
    {
      icon: Shield,
      title: '2. Zero-Friction Customer Trust Score',
      desc: 'Observations are smoothed over sliding windows into a 0–100 Trust Score (80–100 Trusted Customer, 40–79 Step-Up Verification, 0–39 High Risk Bot Lock). Low-confidence spikes never lock out genuine banking clients.',
    },
    {
      icon: Lock,
      title: '3. Privacy-First Data Minimization',
      desc: 'Keyboard telemetry captures press durations and inter-key flight timing in milliseconds only. Typed characters, PINs, passwords, account numbers, and covert fingerprints are strictly excluded.',
    },
    {
      icon: Database,
      title: '4. Server-Side Vault & Wire Protection',
      desc: 'All predictions execute exclusively inside the FastAPI backend. Confirmed bot sessions have their session tokens restricted server-side before wire transfers or account statements can be accessed.',
    },
  ];

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12 space-y-10">
      <div className="space-y-3">
        <span className="inline-block px-3 py-1 rounded-full bg-sky-50 text-sky-600 text-xs font-semibold border border-sky-100">
          Security Architecture
        </span>
        <h1 className="text-3xl font-bold text-slate-900">ApexTrust Security & TRACEGUARD Fraud Shield</h1>
        <p className="text-slate-600 text-base leading-relaxed">
          Engineered for modern digital banking, TRACEGUARD silently verifies human account holders while blocking automated credential-stuffing and scripted transfer bots.
        </p>
      </div>

      <div className="grid sm:grid-cols-2 gap-6">
        {pillars.map((p) => {
          const Icon = p.icon;
          return (
            <div key={p.title} className="bank-card rounded-2xl p-6 space-y-3">
              <div className="w-10 h-10 rounded-xl bg-sky-50 border border-sky-100 flex items-center justify-center text-sky-600">
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="text-lg font-semibold text-slate-900">{p.title}</h3>
              <p className="text-sm text-slate-600 leading-relaxed">{p.desc}</p>
            </div>
          );
        })}
      </div>

      <div className="bank-card rounded-2xl p-6 space-y-3 bg-sky-50/40">
        <h3 className="text-base font-semibold text-slate-900">Banking Compliance & Privacy Standards</h3>
        <ul className="grid sm:grid-cols-2 gap-2.5 text-sm text-slate-700">
          {[
            'Zero password, PIN, or keystroke character logging',
            'Zero covert browser or hardware fingerprinting',
            'Bcrypt password hashing & JWT role-based access',
            'SOC administrator override & full audit trail',
          ].map((item) => (
            <li key={item} className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-sky-500 shrink-0" />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
