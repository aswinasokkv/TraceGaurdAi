import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowDownLeft, ArrowRight, ArrowUpRight, Landmark, ShieldCheck, Wallet } from 'lucide-react';

const RECENT_TX = [
  { id: 'TX-9041', desc: 'Payroll Direct Deposit · Meridian Corp', date: 'Dec 07', amount: '+$6,450.00', type: 'credit' },
  { id: 'TX-9038', desc: 'Apex Cloud Infrastructure Billing', date: 'Dec 06', amount: '-$284.10', type: 'debit' },
  { id: 'TX-9032', desc: 'Treasury Yield Interest Payout', date: 'Dec 05', amount: '+$542.80', type: 'credit' },
  { id: 'TX-9029', desc: 'Merchant Card Purchase · Whole Foods', date: 'Dec 04', amount: '-$148.65', type: 'debit' },
];

export default function UserDashboardPage({ user, sessionState }) {
  if (!user) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <p className="text-slate-600">Please sign in to access your ApexTrust online banking accounts.</p>
        <Link to="/login" className="inline-block px-5 py-2.5 rounded-full bg-slate-950 text-white text-sm font-semibold">
          Sign In
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <div className="rounded-3xl bg-gradient-to-r from-sky-50 to-blue-50 border border-sky-200 p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-sky-700 text-xs font-semibold uppercase tracking-wider">
            <Landmark className="w-4 h-4" />
            Private Banking Account Summary
          </div>
          <h1 className="text-2xl font-bold text-slate-900">Welcome, {user.username}</h1>
          <p className="text-sm text-slate-600">
            {user.email} · Fraud Shield: <span className="text-emerald-600 font-semibold">{sessionState?.status || 'ACTIVE'}</span>
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/resources"
            className="px-5 py-2.5 rounded-full bg-slate-950 text-white text-xs font-semibold flex items-center gap-2 hover:bg-slate-800"
          >
            Bank Vault & Wire Desk
            <ArrowRight className="w-4 h-4" />
          </Link>
          {user.role === 'admin' && (
            <Link
              to="/admin"
              className="px-5 py-2.5 rounded-full bg-white border border-sky-200 text-sky-700 text-xs font-semibold hover:bg-sky-50"
            >
              SOC Console
            </Link>
          )}
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        <div className="bank-card rounded-2xl p-6 space-y-2">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Premier Checking ••4412</span>
            <Wallet className="w-4 h-4 text-sky-500" />
          </div>
          <div className="text-3xl font-bold text-slate-900">$48,290.50</div>
          <div className="text-xs text-emerald-600 font-medium">Available balance</div>
        </div>

        <div className="bank-card rounded-2xl p-6 space-y-2">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Treasury High-Yield ••8842</span>
            <ShieldCheck className="w-4 h-4 text-sky-500" />
          </div>
          <div className="text-3xl font-bold text-slate-900">$142,800.00</div>
          <div className="text-xs text-sky-600 font-medium">4.65% APY · Protected</div>
        </div>

        <div className="bank-card rounded-2xl p-6 space-y-2">
          <div className="text-xs text-slate-500">Behavioural Session</div>
          <div className="text-lg font-mono font-semibold text-sky-700">{sessionState?.session_id || 'Active'}</div>
          <div className="text-xs text-slate-500">Continuous Zero-CAPTCHA protection enabled</div>
        </div>
      </div>

      <div className="bank-card rounded-2xl p-6 space-y-4">
        <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider">Recent Banking Activity</h3>
        <div className="divide-y divide-slate-100">
          {RECENT_TX.map((tx) => (
            <div key={tx.id} className="py-3 flex items-center justify-between text-sm">
              <div className="flex items-center gap-3">
                <div
                  className={`w-8 h-8 rounded-lg flex items-center justify-center ${
                    tx.type === 'credit' ? 'bg-emerald-50 text-emerald-600' : 'bg-slate-100 text-slate-600'
                  }`}
                >
                  {tx.type === 'credit' ? <ArrowDownLeft className="w-4 h-4" /> : <ArrowUpRight className="w-4 h-4" />}
                </div>
                <div>
                  <div className="text-slate-900 font-medium">{tx.desc}</div>
                  <div className="text-xs text-slate-400">{tx.date} · {tx.id}</div>
                </div>
              </div>
              <div className={`font-semibold font-mono ${tx.type === 'credit' ? 'text-emerald-600' : 'text-slate-800'}`}>
                {tx.amount}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
