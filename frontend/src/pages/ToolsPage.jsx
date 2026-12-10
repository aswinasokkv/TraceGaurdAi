import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeftRight,
  Calculator,
  PiggyBank,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import MoneyGrowthChart from '../components/MoneyGrowthChart';

const FX_RATES = {
  USD: 1,
  IDR: 15758.7,
  MYR: 4.48,
  EUR: 0.92,
  GBP: 0.79,
};

export default function ToolsPage() {
  const [amount, setAmount] = useState(1000);
  const [fromCur, setFromCur] = useState('USD');
  const [toCur, setToCur] = useState('IDR');

  const [monthlySave, setMonthlySave] = useState(1200);
  const [years, setYears] = useState(5);

  const converted = ((Number(amount) || 0) / FX_RATES[fromCur]) * FX_RATES[toCur];
  const r = 0.0465 / 12;
  const n = years * 12;
  const projected = monthlySave * ((Math.pow(1 + r, n) - 1) / r);

  return (
    <div className="bg-[#f3f4f6] text-slate-900 pb-12">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-5">
        <div className="grid lg:grid-cols-2 gap-5">
          {/* Currency Converter */}
          <section className="bank-card rounded-[28px] p-6 sm:p-7 space-y-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-10 h-10 rounded-full bg-slate-100 text-[#103b1d] flex items-center justify-center">
                  <ArrowLeftRight className="w-5 h-5 animate-gentle-pulse" />
                </div>
                <div>
                  <div className="text-xs font-medium text-slate-400">Live Mid-Market FX</div>
                  <h1 className="text-lg font-semibold text-slate-900">Currency Converter</h1>
                </div>
              </div>
              <span className="px-3 py-1 rounded-full bg-[#b4f15f]/60 text-[#103b1d] text-xs font-semibold">
                Zero FX Markup
              </span>
            </div>

            <div className="grid sm:grid-cols-2 gap-3">
              <div className="rounded-2xl bg-slate-50 border border-slate-200 p-4 space-y-2">
                <label className="text-xs font-medium text-slate-500">Amount ({fromCur})</label>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    min="0"
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                    className="w-full bg-transparent text-2xl font-semibold text-slate-950 focus:outline-none tabular-nums"
                  />
                  <select
                    value={fromCur}
                    onChange={(e) => setFromCur(e.target.value)}
                    className="px-2.5 py-1.5 rounded-full bg-white border border-slate-200 text-xs font-semibold cursor-pointer"
                  >
                    {Object.keys(FX_RATES).map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="rounded-2xl bg-slate-50 border border-slate-200 p-4 space-y-2">
                <label className="text-xs font-medium text-slate-500">Converted ({toCur})</label>
                <div className="flex items-center gap-2">
                  <div className="w-full text-2xl font-semibold text-[#103b1d] truncate tabular-nums">
                    {converted.toLocaleString(undefined, { maximumFractionDigits: 2 })}
                  </div>
                  <select
                    value={toCur}
                    onChange={(e) => setToCur(e.target.value)}
                    className="px-2.5 py-1.5 rounded-full bg-white border border-slate-200 text-xs font-semibold cursor-pointer"
                  >
                    {Object.keys(FX_RATES).map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => {
                setFromCur(toCur);
                setToCur(fromCur);
              }}
              className="px-4 py-2 rounded-full bg-[#103b1d] hover:bg-[#0b2b14] text-white text-xs font-semibold inline-flex items-center gap-2 cursor-pointer transition"
            >
              <ArrowLeftRight className="w-3.5 h-3.5" />
              Swap Currencies
            </button>
          </section>

          {/* Treasury APY Yield Calculator */}
          <section className="bank-card rounded-[28px] p-6 sm:p-7 space-y-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-10 h-10 rounded-full bg-slate-100 text-[#103b1d] flex items-center justify-center">
                  <PiggyBank className="w-5 h-5 animate-float-slow" />
                </div>
                <div>
                  <div className="text-xs font-medium text-slate-400">4.65% APY Compounding</div>
                  <h2 className="text-lg font-semibold text-slate-900">Wealth Yield Estimator</h2>
                </div>
              </div>
              <Calculator className="w-5 h-5 text-slate-400" />
            </div>

            <div className="space-y-4">
              <div className="space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500 font-medium">Monthly Deposit</span>
                  <span className="font-semibold text-slate-900">${monthlySave.toLocaleString()} / mo</span>
                </div>
                <input
                  type="range"
                  min={100}
                  max={5000}
                  step={100}
                  value={monthlySave}
                  onChange={(e) => setMonthlySave(Number(e.target.value))}
                  className="w-full accent-[#103b1d] cursor-pointer"
                />
              </div>

              <div className="space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="text-slate-500 font-medium">Horizon</span>
                  <span className="font-semibold text-slate-900">{years} years</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={20}
                  step={1}
                  value={years}
                  onChange={(e) => setYears(Number(e.target.value))}
                  className="w-full accent-[#a8ed57] cursor-pointer"
                />
              </div>
            </div>

            <div className="lime-reward-card rounded-2xl p-4 flex items-center justify-between">
              <div>
                <div className="text-xs font-medium text-slate-800/80">Projected Balance</div>
                <div className="text-2xl font-semibold text-slate-950 tabular-nums">
                  ${Math.round(projected).toLocaleString()}
                </div>
              </div>
              <Sparkles className="w-6 h-6 text-[#103b1d] animate-gentle-pulse" />
            </div>
          </section>
        </div>

        <MoneyGrowthChart
          title="USD / Treasury Index Performance"
          subtitle="Live market benchmark"
          multiplier={1.1}
          compact
        />

        {/* Security Architecture Card */}
        <section className="bank-card rounded-[28px] p-6 sm:p-7 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-2xl bg-[#103b1d] text-[#b4f15f] flex items-center justify-center shrink-0">
              <ShieldCheck className="w-6 h-6 animate-gentle-pulse" />
            </div>
            <div>
              <h3 className="text-base font-semibold text-slate-900">
                TRACEGUARD Multimodal Security Architecture
              </h3>
              <p className="text-xs text-slate-500 mt-0.5">
                Inspect how Mouse BiLSTM, Keyboard RF, and Session Anomaly detection protect every transfer without CAPTCHAs.
              </p>
            </div>
          </div>
          <Link
            to="/about"
            className="px-5 py-2.5 rounded-full bg-[#103b1d] hover:bg-[#0b2b14] text-white text-xs font-semibold shrink-0 text-center"
          >
            View Security Details
          </Link>
        </section>
      </div>
    </div>
  );
}
