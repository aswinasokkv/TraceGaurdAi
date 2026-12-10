import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  Landmark,
  Layers,
  Lock,
  Plus,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

const PORTFOLIO_SERIES = {
  '6M': [
    { m: 'Nov', v: 118400 },
    { m: 'Dec', v: 123900 },
    { m: 'Jan', v: 128100 },
    { m: 'Feb', v: 132600 },
    { m: 'Mar', v: 137200 },
    { m: 'Apr', v: 142800 },
  ],
  '1Y': [
    { m: 'May', v: 98000 },
    { m: 'Jul', v: 105400 },
    { m: 'Sep', v: 112900 },
    { m: 'Nov', v: 118400 },
    { m: 'Jan', v: 128100 },
    { m: 'Apr', v: 142800 },
  ],
};

const HOLDINGS = [
  { ticker: 'USTB', name: 'US Treasury Yield Reserve', apy: '4.65% APY', value: '$68,400.00', share: 48, change: '+0.38%' },
  { ticker: 'VOO', name: 'S&P 500 Core Index ETF', apy: 'Equity', value: '$44,200.00', share: 31, change: '+4.12%' },
  { ticker: 'GLD', name: 'Physical Gold Bullion Trust', apy: 'Commodity', value: '$18,900.00', share: 13, change: '+2.45%' },
  { ticker: 'CASH', name: 'Instant Liquidity Sweep', apy: '3.90% APY', value: '$11,300.00', share: 8, change: '+0.15%' },
];

export default function WealthPage() {
  const [range, setRange] = useState('6M');
  const [notice, setNotice] = useState('');

  const handleAllocate = (ticker) => {
    setNotice(`Rebalance order queued for ${ticker} — protected by TRACEGUARD session shield.`);
    window.setTimeout(() => setNotice(''), 3200);
  };

  return (
    <div className="bg-[#f3f4f6] text-slate-900 pb-12">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-5">
        {notice && (
          <div className="animate-pop-in rounded-2xl bg-white border border-emerald-200 px-4 py-2.5 text-xs text-emerald-800 font-medium shadow-xs">
            {notice}
          </div>
        )}

        <div className="grid lg:grid-cols-12 gap-5">
          {/* Total Wealth Growth Card */}
          <section className="lg:col-span-8 bank-card rounded-[28px] p-6 sm:p-7 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="w-10 h-10 rounded-full bg-slate-100 text-[#103b1d] flex items-center justify-center">
                  <TrendingUp className="w-5 h-5 animate-gentle-pulse" />
                </div>
                <div>
                  <div className="text-xs font-medium text-slate-400">Net Wealth Portfolio</div>
                  <h1 className="text-lg font-semibold text-slate-900">Treasury & Asset Growth</h1>
                </div>
              </div>

              <div className="inline-flex items-center p-1 rounded-full bg-slate-100 border border-slate-200/80">
                {['6M', '1Y'].map((r) => (
                  <button
                    key={r}
                    type="button"
                    onClick={() => setRange(r)}
                    className={`px-3.5 py-1 rounded-full text-xs font-semibold transition cursor-pointer ${
                      range === r ? 'bg-white text-slate-900 shadow-xs' : 'text-slate-500 hover:text-slate-900'
                    }`}
                  >
                    {r}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap items-baseline gap-3">
              <span className="text-4xl font-semibold tracking-tight text-slate-950 tabular-nums">
                $142,800.00
              </span>
              <span className="px-2.5 py-1 rounded-full bg-[#b4f15f]/60 text-[#103b1d] text-xs font-semibold">
                +20.6% ({range})
              </span>
            </div>

            <div className="h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={PORTFOLIO_SERIES[range]}>
                  <defs>
                    <linearGradient id="limeWealth" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#a8ed57" stopOpacity={0.65} />
                      <stop offset="95%" stopColor="#a8ed57" stopOpacity={0.05} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="m" stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis hide domain={['dataMin - 10000', 'dataMax + 5000']} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#ffffff',
                      borderRadius: '16px',
                      borderColor: '#e2e8f0',
                      fontSize: '12px',
                    }}
                    formatter={(v) => [`$${Number(v).toLocaleString()}`, 'Portfolio']}
                  />
                  <Area
                    type="monotone"
                    dataKey="v"
                    stroke="#103b1d"
                    strokeWidth={2.5}
                    fill="url(#limeWealth)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </section>

          {/* Lime Vault Shortcut Card */}
          <section className="lg:col-span-4 lime-reward-card rounded-[28px] p-6 sm:p-7 flex flex-col justify-between relative overflow-hidden">
            <svg
              aria-hidden="true"
              viewBox="0 0 120 120"
              className="w-40 h-40 text-[#93da3f]/60 absolute -top-4 -right-4 pointer-events-none animate-float-slow"
              fill="currentColor"
            >
              <path d="M60 0 C64 42, 78 56, 120 60 C78 64, 64 78, 60 120 C56 78, 42 64, 0 60 C42 56, 56 42, 60 0 Z" />
            </svg>

            <div className="flex items-center justify-between relative z-10">
              <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#103b1d] text-white text-[11px] font-bold">
                <Lock className="w-3.5 h-3.5 text-[#b4f15f]" />
                BANK VAULT
              </span>
              <ShieldCheck className="w-5 h-5 text-[#103b1d] animate-gentle-pulse" />
            </div>

            <div className="space-y-2 py-5 relative z-10">
              <div className="text-xs font-medium text-slate-800/80">Protected Wire & Treasury Desk</div>
              <div className="text-2xl font-semibold text-slate-950">4.65% APY Active</div>
              <p className="text-xs text-slate-800/80 leading-relaxed">
                Zero-CAPTCHA server-side protection guards high-value FedWire & ACH redemptions.
              </p>
            </div>

            <div className="flex items-center justify-between gap-3 relative z-10">
              <Link
                to="/resources"
                className="group flex-1 py-2.5 px-4 rounded-full bg-[#103b1d] hover:bg-[#0b2b14] text-white text-xs font-semibold flex items-center justify-center gap-2 transition"
              >
                <Landmark className="w-3.5 h-3.5" />
                Open Bank Vault
                <ArrowUpRight className="w-3.5 h-3.5 icon-nudge-tr" />
              </Link>
            </div>
          </section>
        </div>

        {/* Holdings Breakdown */}
        <section className="bank-card rounded-[28px] p-6 sm:p-7 space-y-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="w-9 h-9 rounded-full bg-slate-100 text-slate-700 flex items-center justify-center">
                <Layers className="w-4 h-4" />
              </div>
              <h2 className="text-base font-semibold text-slate-900">Asset Allocation</h2>
            </div>
            <span className="text-xs text-slate-500">Auto-rebalancing enabled</span>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {HOLDINGS.map((h) => (
              <div
                key={h.ticker}
                className="rounded-2xl bg-slate-50/80 border border-slate-200/80 p-4 flex flex-col justify-between space-y-4 hover:bg-white transition"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <span className="text-xs font-bold text-[#103b1d] bg-[#b4f15f]/60 px-2 py-0.5 rounded-full">
                      {h.ticker}
                    </span>
                    <div className="text-sm font-semibold text-slate-900 mt-2">{h.name}</div>
                    <div className="text-[11px] text-slate-400">{h.apy}</div>
                  </div>
                  <span className="text-xs font-semibold text-emerald-600">{h.change}</span>
                </div>

                <div className="space-y-2">
                  <div className="flex items-baseline justify-between">
                    <span className="text-lg font-semibold text-slate-950 tabular-nums">{h.value}</span>
                    <span className="text-xs font-medium text-slate-500">{h.share}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-200 overflow-hidden">
                    <div className="h-full rounded-full bg-[#a8ed57]" style={{ width: `${h.share}%` }} />
                  </div>
                  <button
                    type="button"
                    onClick={() => handleAllocate(h.ticker)}
                    className="w-full mt-1 py-1.5 rounded-full bg-white hover:bg-slate-100 border border-slate-200 text-[11px] font-semibold text-slate-800 flex items-center justify-center gap-1 cursor-pointer transition"
                  >
                    <Plus className="w-3 h-3" />
                    Top Up {h.ticker}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
