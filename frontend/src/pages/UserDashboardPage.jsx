import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Landmark, ShieldCheck } from 'lucide-react';
import HomePage from './HomePage';

export default function UserDashboardPage({ user, sessionState }) {
  if (!user) {
    return (
      <div className="max-w-xl mx-auto px-4 py-16 text-center space-y-4">
        <p className="text-slate-600">Please sign in to access your online banking accounts.</p>
        <Link to="/login" className="inline-block px-5 py-2.5 rounded-full bg-[#103b1d] text-white text-sm font-semibold">
          Sign In
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6">
        <div className="bank-card rounded-[24px] px-6 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-[#b4f15f] text-[#103b1d] flex items-center justify-center">
              <Landmark className="w-5 h-5" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900">
                Welcome, {user.username}
              </div>
              <div className="text-xs text-slate-500 flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
                <span>
                  {user.email} · Fraud Shield: <strong className="text-emerald-700">{sessionState?.status || 'ACTIVE'}</strong>
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <Link
              to="/resources"
              className="px-4 py-2 rounded-full bg-[#103b1d] hover:bg-[#0b2b14] text-white text-xs font-semibold flex items-center gap-1.5"
            >
              Bank Vault & Wire Desk
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
            {user.role === 'admin' && (
              <Link
                to="/admin"
                className="px-4 py-2 rounded-full bg-[#b4f15f] text-slate-900 text-xs font-semibold hover:bg-[#a3e649]"
              >
                SOC Console
              </Link>
            )}
          </div>
        </div>
      </div>

      <HomePage />
    </div>
  );
}
