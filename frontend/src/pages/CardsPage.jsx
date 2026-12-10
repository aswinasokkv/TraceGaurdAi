import React, { useState } from 'react';
import {
  CreditCard,
  Eye,
  EyeOff,
  Globe,
  Lock,
  ShieldCheck,
  Snowflake,
  Sparkles,
  Wifi,
} from 'lucide-react';
import MoneyGrowthChart from '../components/MoneyGrowthChart';
import SmartCardShowcase from '../components/SmartCardShowcase';

export default function CardsPage() {
  const [frozen, setFrozen] = useState(false);
  const [showCvv, setShowCvv] = useState(false);
  const [limit, setLimit] = useState(12500);
  const [contactless, setContactless] = useState(true);
  const [onlinePayments, setOnlinePayments] = useState(true);
  const [international, setInternational] = useState(false);

  return (
    <div className="bg-[#f3f4f6] text-slate-900 pb-12">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-5">
        <div className="grid lg:grid-cols-12 gap-5">
          {/* Physical & Virtual Cards Showcase */}
          <section className="lg:col-span-7 bank-card rounded-[28px] p-6 sm:p-7 space-y-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-10 h-10 rounded-full bg-slate-100 text-[#103b1d] flex items-center justify-center">
                  <CreditCard className="w-5 h-5 animate-gentle-pulse" />
                </div>
                <div>
                  <div className="text-xs font-medium text-slate-400">Active Payment Cards</div>
                  <h1 className="text-lg font-semibold text-slate-900">Your Cards</h1>
                </div>
              </div>
              <span
                className={`px-3 py-1 rounded-full text-xs font-semibold ${
                  frozen ? 'bg-sky-100 text-sky-700' : 'bg-[#b4f15f]/60 text-[#103b1d]'
                }`}
              >
                {frozen ? 'Frozen' : '2 Active'}
              </span>
            </div>

            <div className="grid sm:grid-cols-2 gap-4">
              {/* Forest Green Metal Card */}
              <div
                className={`rounded-[24px] p-5 text-white flex flex-col justify-between min-h-[195px] relative overflow-hidden transition-all ${
                  frozen
                    ? 'bg-slate-700 opacity-85'
                    : 'bg-gradient-to-br from-[#103b1d] via-[#154b25] to-[#0b2a14]'
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="px-2.5 py-1 rounded-full bg-[#b4f15f] text-[#103b1d] text-[10px] font-bold">
                    PRIORITY METAL
                  </span>
                  <Wifi className="w-4 h-4 text-white/75 rotate-90 animate-gentle-pulse" />
                </div>

                <div className="space-y-1 my-4">
                  <div className="text-[11px] text-white/70">Card Number</div>
                  <div className="font-mono text-base font-semibold tracking-wider">
                    4912 •••• •••• 4412
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs">
                  <div>
                    <div className="text-[10px] text-white/60">Card Holder</div>
                    <div className="font-semibold">Siburian</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-white/60">Exp</div>
                    <div className="font-mono">08/29</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-white/60">CVV</div>
                    <div className="font-mono">{showCvv ? '842' : '•••'}</div>
                  </div>
                </div>
              </div>

              {/* Lime Virtual Card */}
              <div className="lime-reward-card rounded-[24px] p-5 text-slate-950 flex flex-col justify-between min-h-[195px] relative overflow-hidden">
                <svg
                  aria-hidden="true"
                  viewBox="0 0 120 120"
                  className="w-32 h-32 text-[#93da3f]/60 absolute -bottom-4 -right-4 pointer-events-none animate-float-slow"
                  fill="currentColor"
                >
                  <path d="M60 0 C64 42, 78 56, 120 60 C78 64, 64 78, 60 120 C56 78, 42 64, 0 60 C42 56, 56 42, 60 0 Z" />
                </svg>

                <div className="flex items-center justify-between relative z-10">
                  <span className="px-2.5 py-1 rounded-full bg-[#103b1d] text-white text-[10px] font-bold">
                    VIRTUAL CARD
                  </span>
                  <Sparkles className="w-4 h-4 text-[#103b1d]" />
                </div>

                <div className="space-y-1 my-4 relative z-10">
                  <div className="text-[11px] text-slate-800/75">Online & Travel</div>
                  <div className="font-mono text-base font-semibold tracking-wider">
                    5390 •••• •••• 8842
                  </div>
                </div>

                <div className="flex items-center justify-between text-xs relative z-10">
                  <div>
                    <div className="text-[10px] text-slate-800/65">Rewards Rate</div>
                    <div className="font-semibold">3.0% Cashback</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-800/65">CVV</div>
                    <div className="font-mono font-semibold">{showCvv ? '319' : '•••'}</div>
                  </div>
                </div>
              </div>
            </div>

            <div className="flex flex-wrap gap-2.5">
              <button
                type="button"
                onClick={() => setFrozen((f) => !f)}
                className={`px-4 py-2.5 rounded-full text-xs font-semibold flex items-center gap-2 transition cursor-pointer ${
                  frozen
                    ? 'bg-[#b4f15f] text-[#103b1d]'
                    : 'bg-[#103b1d] hover:bg-[#0b2b14] text-white'
                }`}
              >
                <Snowflake className="w-3.5 h-3.5" />
                {frozen ? 'Unfreeze Card' : 'Freeze Card'}
              </button>
              <button
                type="button"
                onClick={() => setShowCvv((s) => !s)}
                className="px-4 py-2.5 rounded-full bg-white hover:bg-slate-50 border border-slate-300 text-slate-800 text-xs font-semibold flex items-center gap-2 transition cursor-pointer"
              >
                {showCvv ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                {showCvv ? 'Hide CVV' : 'Show CVV'}
              </button>
            </div>
          </section>

          {/* Card Controls */}
          <section className="lg:col-span-5 bank-card rounded-[28px] p-6 sm:p-7 flex flex-col justify-between space-y-5">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900">Spending & Security Controls</h2>
              <ShieldCheck className="w-5 h-5 text-emerald-600 animate-gentle-pulse" />
            </div>

            <div className="rounded-2xl bg-slate-50 border border-slate-200/80 p-4 space-y-2.5">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-slate-600">Monthly Spending Limit</span>
                <span className="font-semibold text-slate-950 tabular-nums">
                  ${limit.toLocaleString()}
                </span>
              </div>
              <input
                type="range"
                min={1000}
                max={25000}
                step={500}
                value={limit}
                onChange={(e) => setLimit(Number(e.target.value))}
                className="w-full accent-[#103b1d] cursor-pointer"
              />
              <div className="flex justify-between text-[11px] text-slate-400">
                <span>$1,000</span>
                <span>$25,000</span>
              </div>
            </div>

            <div className="space-y-3">
              {[
                { label: 'Contactless Tap-to-Pay', icon: Wifi, val: contactless, set: setContactless },
                { label: 'Online & Subscription Billing', icon: Lock, val: onlinePayments, set: setOnlinePayments },
                { label: 'International Travel Spend', icon: Globe, val: international, set: setInternational },
              ].map((ctrl) => {
                const Icon = ctrl.icon;
                return (
                  <div
                    key={ctrl.label}
                    className="flex items-center justify-between p-3.5 rounded-2xl border border-slate-200/80 bg-white"
                  >
                    <div className="flex items-center gap-3 text-xs font-semibold text-slate-800">
                      <div className="w-8 h-8 rounded-full bg-slate-100 flex items-center justify-center text-[#103b1d]">
                        <Icon className="w-4 h-4" />
                      </div>
                      <span>{ctrl.label}</span>
                    </div>
                    <button
                      type="button"
                      onClick={() => ctrl.set(!ctrl.val)}
                      aria-pressed={ctrl.val}
                      className={`w-11 h-6 rounded-full p-0.5 transition cursor-pointer ${
                        ctrl.val ? 'bg-[#a8ed57]' : 'bg-slate-200'
                      }`}
                    >
                      <div
                        className={`w-5 h-5 rounded-full bg-white shadow-xs transition-transform ${
                          ctrl.val ? 'translate-x-5' : 'translate-x-0'
                        }`}
                      />
                    </button>
                  </div>
                );
              })}
            </div>
          </section>
        </div>

        <SmartCardShowcase />

        <MoneyGrowthChart
          title="Card Cashback & Rewards Value"
          subtitle="Live 3.0% rewards compounding"
          multiplier={0.132}
          compact
        />
      </div>
    </div>
  );
}
