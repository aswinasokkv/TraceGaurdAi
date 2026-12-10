import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowDownLeft,
  ArrowUpRight,
  Check,
  Copy,
  Eye,
  EyeOff,
  MoreHorizontal,
  Plus,
  Receipt,
  ShoppingBag,
  Sparkles,
  Star,
  Ticket,
  Upload,
  Wallet,
  X,
} from 'lucide-react';
import MoneyGrowthChart from '../components/MoneyGrowthChart';
import SmartCardShowcase from '../components/SmartCardShowcase';

const CURRENCIES = {
  USD: { flag: '🇺🇸', balance: '$92,142.10', symbol: '$' },
  IDR: { flag: '🇮🇩', balance: 'Rp 1,452,040,000', symbol: 'Rp ' },
  MYR: { flag: '🇲🇾', balance: 'RM 412,890.50', symbol: 'RM ' },
};

const SPENDING_MONTHS = {
  April: {
    total: '$916.10',
    delta: '+12%',
    notePrefix: 'Rent spending is up',
    noteValue: '8.4%',
    items: [
      { label: 'Rent', amount: '$500.02', pct: 55 },
      { label: 'Transport', amount: '$217.00', pct: 23 },
      { label: 'Food', amount: '$100.00', pct: 11 },
      { label: 'Entertainment', amount: '$100.00', pct: 11 },
    ],
  },
  March: {
    total: '$818.00',
    delta: '+4%',
    notePrefix: 'Food spending is down',
    noteValue: '3.2%',
    items: [
      { label: 'Rent', amount: '$460.00', pct: 56 },
      { label: 'Transport', amount: '$188.00', pct: 23 },
      { label: 'Food', amount: '$95.00', pct: 12 },
      { label: 'Entertainment', amount: '$75.00', pct: 9 },
    ],
  },
};

const INITIAL_TX = [
  {
    id: 'tx-salary',
    title: 'Salary Payment',
    time: 'Today, 09.00 AM',
    amount: '+$5,000.00',
    positive: true,
    iconBg: 'bg-sky-50 text-sky-600',
    glyph: '∞',
  },
  {
    id: 'tx-macbook',
    title: 'Buy - Macbook Pro',
    time: 'Yesterday, 2.30 PM',
    amount: '-$4,000.00',
    positive: false,
    iconBg: 'bg-slate-100 text-slate-900',
    glyph: '',
  },
  {
    id: 'tx-gpay',
    title: 'Refund - Google Pay',
    time: 'Apr 1, 2026',
    amount: '+$120.00',
    positive: true,
    iconBg: 'bg-emerald-50 text-emerald-600',
    glyph: 'G',
  },
];

export default function HomePage() {
  const [currency, setCurrency] = useState('USD');
  const [hideBalance, setHideBalance] = useState(false);
  const [hidePoints, setHidePoints] = useState(false);
  const [hideVoucher, setHideVoucher] = useState(false);
  const [copied, setCopied] = useState(false);
  const [month, setMonth] = useState('April');
  const [pendingStatus, setPendingStatus] = useState('pending'); // pending | confirmed | dismissed
  const [transactions, setTransactions] = useState(INITIAL_TX);
  const [actionToast, setActionToast] = useState('');

  const spending = SPENDING_MONTHS[month];

  const handleCopyAccount = () => {
    navigator.clipboard?.writeText('90340222748').catch(() => {});
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  };

  const handlePendingAction = (choice) => {
    setPendingStatus(choice);
    if (choice === 'confirmed') {
      setTransactions((prev) => [
        {
          id: 'tx-asivest',
          title: 'Asivest Subscriptions',
          time: 'Just now',
          amount: '-$300.00',
          positive: false,
          iconBg: 'bg-amber-50 text-amber-700',
          glyph: '▲',
        },
        ...prev,
      ]);
    }
  };

  const handleRequestBalance = () => {
    setActionToast('Payment request link generated for account 90340222748.');
    window.setTimeout(() => setActionToast(''), 3000);
  };

  return (
    <div className="bg-[#f3f4f6] text-slate-900 pb-12">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-5">
        {actionToast && (
          <div className="rounded-2xl bg-white border border-emerald-200 px-4 py-2.5 text-xs text-emerald-800 font-medium shadow-xs flex items-center justify-between">
            <span>{actionToast}</span>
            <button type="button" onClick={() => setActionToast('')} className="text-slate-400 hover:text-slate-700 cursor-pointer">
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {/* Row 1: Active Balance (60%) + Priority Rewards (40%) */}
        <div className="grid lg:grid-cols-12 gap-5">
          {/* Active Balance Card */}
          <section className="lg:col-span-7 bank-card rounded-[28px] p-6 sm:p-7 flex flex-col justify-between min-h-[270px]">
            <div className="flex flex-wrap items-start justify-between gap-4">
              {/* Currency Selector Pill */}
              <div className="inline-flex items-center p-1 rounded-full bg-slate-100/90 border border-slate-200/70">
                {Object.entries(CURRENCIES).map(([code, meta]) => {
                  const active = currency === code;
                  return (
                    <button
                      key={code}
                      type="button"
                      onClick={() => setCurrency(code)}
                      className={`px-3 py-1 rounded-full text-xs font-semibold flex items-center gap-1.5 transition cursor-pointer ${
                        active
                          ? 'bg-white text-slate-900 shadow-xs'
                          : 'text-slate-500 hover:text-slate-900'
                      }`}
                    >
                      {active && <span className="text-sm leading-none">{meta.flag}</span>}
                      <span>{code}</span>
                    </button>
                  );
                })}
              </div>

              {/* Account Number */}
              <div className="text-right">
                <div className="text-[11px] font-medium text-slate-400">Account Number</div>
                <button
                  type="button"
                  onClick={handleCopyAccount}
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-slate-900 hover:text-slate-700 cursor-pointer mt-0.5"
                >
                  <span className="tracking-tight">90340222748</span>
                  {copied ? (
                    <Check className="w-3.5 h-3.5 text-emerald-600" />
                  ) : (
                    <Copy className="w-3.5 h-3.5 text-slate-400" />
                  )}
                </button>
              </div>
            </div>

            {/* Balance */}
            <div className="py-5">
              <div className="text-xs font-medium text-slate-500 mb-1.5">Active Balance</div>
              <div className="flex items-center gap-3">
                <span className="text-4xl sm:text-[44px] font-semibold tracking-tight text-slate-950 leading-none tabular-nums">
                  {hideBalance ? `${CURRENCIES[currency].symbol}••••••` : CURRENCIES[currency].balance}
                </span>
                <button
                  type="button"
                  onClick={() => setHideBalance((v) => !v)}
                  aria-label="Toggle balance visibility"
                  className="w-8 h-8 rounded-full bg-slate-100 hover:bg-slate-200 text-slate-500 flex items-center justify-center transition cursor-pointer"
                >
                  {hideBalance ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {/* Actions */}
            <div className="flex items-center justify-between gap-3 pt-1">
              <div className="flex flex-wrap items-center gap-2.5">
                <Link
                  to="/resources"
                  className="group px-4 py-2.5 rounded-full bg-[#103b1d] hover:bg-[#0b2b14] text-white text-xs font-semibold flex items-center gap-2 transition shadow-xs"
                >
                  <Upload className="w-3.5 h-3.5 icon-nudge-up" />
                  Transfer Balance
                </Link>
                <button
                  type="button"
                  onClick={handleRequestBalance}
                  className="group px-4 py-2.5 rounded-full bg-white hover:bg-slate-50 border border-slate-300 text-slate-800 text-xs font-semibold flex items-center gap-2 transition cursor-pointer"
                >
                  <ArrowDownLeft className="w-3.5 h-3.5 transition-transform group-hover:-translate-x-0.5 group-hover:translate-y-0.5" />
                  Request Balance
                </button>
                <Link
                  to="/cards"
                  aria-label="Manage cards"
                  className="w-9 h-9 rounded-full hover:bg-slate-100 text-slate-600 flex items-center justify-center transition"
                >
                  <MoreHorizontal className="w-4 h-4" />
                </Link>
              </div>

              <Link
                to="/wealth"
                aria-label="Open Wealth Portfolio"
                className="group w-12 h-12 rounded-full bg-[#b4f15f] hover:bg-[#a3e649] text-slate-900 flex items-center justify-center transition shadow-xs shrink-0"
              >
                <ArrowUpRight className="w-5 h-5 icon-nudge-tr" />
              </Link>
            </div>
          </section>

          {/* Priority Rewards Card */}
          <section className="lg:col-span-5 lime-reward-card rounded-[28px] p-6 sm:p-7 flex flex-col justify-between min-h-[270px] relative overflow-hidden">
            {/* Subtle decorative 4-point star watermark matching reference */}
            <svg
              aria-hidden="true"
              viewBox="0 0 120 120"
              className="w-44 h-44 text-[#93da3f]/55 absolute -top-4 -right-4 pointer-events-none animate-float-slow"
              fill="currentColor"
            >
              <path d="M60 0 C64 42, 78 56, 120 60 C78 64, 64 78, 60 120 C56 78, 42 64, 0 60 C42 56, 56 42, 60 0 Z" />
            </svg>

            <div className="flex items-center justify-between relative z-10">
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#103b1d] text-white text-[11px] font-bold tracking-wide">
                <span>PRIORITY</span>
                <span className="w-5 h-5 rounded-full bg-[#b4f15f] text-[#103b1d] flex items-center justify-center animate-gentle-pulse">
                  <Plus className="w-3.5 h-3.5 stroke-[2.5]" />
                </span>
              </div>

              <Link
                to="/wealth"
                aria-label="Rewards and Wealth details"
                className="w-9 h-9 rounded-full bg-white/30 hover:bg-white/45 text-slate-900 flex items-center justify-center transition"
              >
                <MoreHorizontal className="w-4 h-4" />
              </Link>
            </div>

            <div className="py-4 relative z-10">
              <div className="text-xs font-medium text-slate-800/80 mb-1.5">Your Rewards</div>
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="text-3xl sm:text-[38px] font-semibold tracking-tight text-slate-950 leading-none tabular-nums">
                  $12,172.07
                </span>
                <span className="px-2.5 py-1 rounded-full bg-white/90 text-emerald-700 text-[11px] font-semibold shadow-2xs">
                  +40% this month
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 relative z-10">
              <div className="rounded-2xl bg-white/35 backdrop-blur-xs border border-white/40 px-4 py-3 flex items-start justify-between">
                <div>
                  <div className="text-[11px] text-slate-700 font-medium">Delibix Points</div>
                  <div className="flex items-center gap-1.5 mt-1 text-base font-semibold text-slate-950">
                    <Star className="w-4 h-4 text-slate-700" />
                    <span>{hidePoints ? '••••' : '4,780'}</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setHidePoints((v) => !v)}
                  aria-label="Toggle points visibility"
                  className="text-slate-700/80 hover:text-slate-950 cursor-pointer"
                >
                  {hidePoints ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                </button>
              </div>

              <div className="rounded-2xl bg-white/35 backdrop-blur-xs border border-white/40 px-4 py-3 flex items-start justify-between">
                <div>
                  <div className="text-[11px] text-slate-700 font-medium">Voucher</div>
                  <div className="flex items-center gap-1.5 mt-1 text-base font-semibold text-slate-950">
                    <Ticket className="w-4 h-4 text-slate-700" />
                    <span>{hideVoucher ? '•••' : '124'}</span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setHideVoucher((v) => !v)}
                  aria-label="Toggle voucher visibility"
                  className="text-slate-700/80 hover:text-slate-950 cursor-pointer"
                >
                  {hideVoucher ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                </button>
              </div>
            </div>
          </section>
        </div>

        {/* Row 2: Spending + Earning + Transactions */}
        <div className="grid lg:grid-cols-3 gap-5">
          {/* Spending Card */}
          <section className="bank-card rounded-[28px] p-6 flex flex-col justify-between space-y-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-full bg-slate-100 text-slate-700 flex items-center justify-center">
                  <ShoppingBag className="w-4 h-4" />
                </div>
                <h2 className="text-base font-semibold text-slate-900">Spending</h2>
              </div>
              <button
                type="button"
                onClick={() => setMonth((m) => (m === 'April' ? 'March' : 'April'))}
                className="px-3.5 py-1.5 rounded-full border border-slate-200 text-xs font-medium text-slate-700 hover:bg-slate-50 cursor-pointer"
              >
                {month}
              </button>
            </div>

            {/* Segmented Donut Ring */}
            <div className="flex flex-col items-center justify-center py-1">
              <div className="relative w-40 h-40 flex items-center justify-center">
                <svg viewBox="0 0 120 120" className="w-full h-full -rotate-90">
                  <circle
                    cx="60"
                    cy="60"
                    r="48"
                    fill="none"
                    stroke="#d1d5db"
                    strokeWidth="10"
                    strokeDasharray="92 210"
                    strokeDashoffset="0"
                    strokeLinecap="round"
                  />
                  <circle
                    cx="60"
                    cy="60"
                    r="48"
                    fill="none"
                    stroke="#a8ed57"
                    strokeWidth="10"
                    strokeDasharray="135 170"
                    strokeDashoffset="-105"
                    strokeLinecap="round"
                  />
                  <circle
                    cx="60"
                    cy="60"
                    r="48"
                    fill="none"
                    stroke="#e5e7eb"
                    strokeWidth="10"
                    strokeDasharray="45 260"
                    strokeDashoffset="-250"
                    strokeLinecap="round"
                  />
                </svg>
                <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                  <span className="text-xl font-semibold text-slate-950 tabular-nums">{spending.total}</span>
                  <span className="text-xs font-semibold text-rose-500 mt-0.5">{spending.delta}</span>
                </div>
              </div>

              <div className="mt-3 inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-slate-50 border border-slate-200/80 text-xs text-slate-600">
                <Sparkles className="w-3.5 h-3.5 text-slate-500" />
                <span>
                  {spending.notePrefix}{' '}
                  <strong className="text-rose-500 font-semibold">{spending.noteValue}</strong>
                </span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-x-4 gap-y-2.5 pt-1 text-xs">
              {spending.items.map((item, idx) => (
                <div key={item.label} className="flex items-center gap-2 text-slate-600">
                  <span
                    className={`w-2 h-2 rounded-full shrink-0 ${
                      idx === 0 ? 'bg-[#103b1d]' : idx === 1 ? 'bg-[#a8ed57]' : 'bg-slate-300'
                    }`}
                  />
                  <span className="truncate">
                    <strong className="text-slate-900 font-medium">{item.label}</strong>{' '}
                    <span className="text-slate-500">{item.amount}</span>
                  </span>
                </div>
              ))}
            </div>
          </section>

          {/* Earning Card */}
          <section className="bank-card rounded-[28px] p-6 flex flex-col justify-between space-y-5">
            <div className="flex items-start justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-full bg-slate-100 text-slate-700 flex items-center justify-center">
                  <Wallet className="w-4 h-4" />
                </div>
                <h2 className="text-base font-semibold text-slate-900">Earning</h2>
              </div>

              <div className="text-right">
                <div className="inline-flex items-center gap-1 text-xs font-semibold text-slate-800">
                  <span className="w-3.5 h-3.5 rounded-full border border-slate-400 flex items-center justify-center text-[9px]">
                    ◎
                  </span>
                  <span>$8400</span>
                </div>
                <div className="w-16 h-1.5 rounded-full bg-slate-200 mt-1 overflow-hidden">
                  <div className="h-full w-4/5 rounded-full bg-orange-500" />
                </div>
              </div>
            </div>

            <div>
              <div className="text-3xl sm:text-[34px] font-semibold tracking-tight text-slate-950 leading-none tabular-nums">
                $7,110.12
              </div>
              <div className="text-xs font-medium text-slate-500 mt-1.5">
                <span className="text-emerald-600 font-semibold">+18%</span> vs last month
              </div>
            </div>

            <div className="space-y-3.5">
              {[
                { label: 'Investment', amount: '$2,000.00', pct: 28, highlight: false },
                { label: 'Salary', amount: '$4,000.00', pct: 51, highlight: true },
                { label: 'Freelance', amount: '$1,335.01', pct: 18, highlight: false },
                { label: 'Others', amount: '$486.00', pct: 8, highlight: false },
              ].map((row) => (
                <div key={row.label} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className={row.highlight ? 'font-semibold text-slate-900' : 'text-slate-500'}>
                      {row.label}
                    </span>
                    <span className={row.highlight ? 'font-semibold text-slate-950' : 'text-slate-500'}>
                      {row.amount}
                    </span>
                  </div>
                  <div className="relative h-2 rounded-full bg-slate-100 flex items-center">
                    <div
                      className={`h-full rounded-full ${
                        row.highlight ? 'bg-[#a8ed57]' : 'bg-slate-200/90'
                      }`}
                      style={{ width: `${row.pct}%` }}
                    />
                    {row.highlight && (
                      <span className="ml-1 px-2 py-0.5 rounded-full bg-[#103b1d] text-white text-[10px] font-bold leading-none">
                        {row.pct}%
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </section>

          {/* Transactions Card */}
          <section className="bank-card rounded-[28px] p-6 flex flex-col justify-between space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-9 h-9 rounded-full bg-slate-100 text-slate-700 flex items-center justify-center">
                  <Receipt className="w-4 h-4" />
                </div>
                <h2 className="text-base font-semibold text-slate-900">Transactions</h2>
              </div>
              <Link
                to="/transactions"
                aria-label="View all transactions"
                className="w-8 h-8 rounded-full border border-slate-200 hover:bg-slate-50 text-slate-600 flex items-center justify-center transition"
              >
                <MoreHorizontal className="w-4 h-4" />
              </Link>
            </div>

            <div className="space-y-3">
              {pendingStatus === 'pending' && (
                <div className="rounded-2xl border border-slate-200/90 bg-slate-50/60 p-3 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <div className="w-9 h-9 rounded-full bg-white border border-slate-200 flex items-center justify-center text-xs font-bold text-slate-900 shrink-0">
                      ▲
                    </div>
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-slate-900 truncate">
                        Asivest Subscriptions $300
                      </div>
                      <div className="text-[11px] font-medium text-orange-500">
                        Payment confirmation
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      type="button"
                      onClick={() => handlePendingAction('confirmed')}
                      aria-label="Approve payment"
                      className="w-7 h-7 rounded-full bg-[#b4f15f] hover:bg-[#a3e649] text-slate-900 flex items-center justify-center cursor-pointer transition"
                    >
                      <Check className="w-3.5 h-3.5 stroke-[2.5]" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handlePendingAction('dismissed')}
                      aria-label="Decline payment"
                      className="w-7 h-7 rounded-full bg-white border border-slate-200 hover:bg-slate-100 text-slate-600 flex items-center justify-center cursor-pointer transition"
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              )}

              <div className="divide-y divide-slate-100">
                {transactions.slice(0, 3).map((tx) => (
                  <div key={tx.id} className="py-2.5 flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3 min-w-0">
                      <div
                        className={`w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold shrink-0 ${tx.iconBg}`}
                      >
                        {tx.glyph}
                      </div>
                      <div className="min-w-0">
                        <div className="text-xs font-semibold text-slate-900 truncate">{tx.title}</div>
                        <div className="text-[11px] text-slate-400">{tx.time}</div>
                      </div>
                    </div>
                    <div
                      className={`text-xs font-semibold tabular-nums shrink-0 ${
                        tx.positive ? 'text-emerald-600' : 'text-rose-500'
                      }`}
                    >
                      {tx.amount}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        </div>

        {/* Row 3: Live Increasing Money Value Market Graph */}
        <MoneyGrowthChart
          title="Money Value & Portfolio Growth"
          subtitle="Real-time asset & cash appreciation"
          multiplier={1}
        />

        {/* Row 4: Smart Card Showcase & Interactive Transaction Strip */}
        <SmartCardShowcase />
      </div>
    </div>
  );
}
