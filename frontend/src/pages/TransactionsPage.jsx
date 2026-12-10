import React, { useState } from 'react';
import { Check, Receipt, Search, X } from 'lucide-react';

const ALL_TX = [
  { id: '1', title: 'Salary Payment', category: 'Income', time: 'Today, 09.00 AM', amount: '+$5,000.00', positive: true, glyph: '∞', bg: 'bg-sky-50 text-sky-600' },
  { id: '2', title: 'Buy - Macbook Pro', category: 'Shopping', time: 'Yesterday, 2.30 PM', amount: '-$4,000.00', positive: false, glyph: '', bg: 'bg-slate-100 text-slate-900' },
  { id: '3', title: 'Refund - Google Pay', category: 'Income', time: 'Apr 1, 2026', amount: '+$120.00', positive: true, glyph: 'G', bg: 'bg-emerald-50 text-emerald-600' },
  { id: '4', title: 'Apex Cloud Infrastructure', category: 'Subscriptions', time: 'Mar 29, 2026', amount: '-$284.10', positive: false, glyph: '☁', bg: 'bg-indigo-50 text-indigo-600' },
  { id: '5', title: 'Whole Foods Market', category: 'Shopping', time: 'Mar 27, 2026', amount: '-$148.65', positive: false, glyph: 'W', bg: 'bg-emerald-50 text-emerald-700' },
  { id: '6', title: 'Treasury Yield Payout', category: 'Income', time: 'Mar 25, 2026', amount: '+$542.80', positive: true, glyph: '★', bg: 'bg-[#b4f15f]/40 text-[#103b1d]' },
];

export default function TransactionsPage() {
  const [query, setQuery] = useState('');
  const [cat, setCat] = useState('All');
  const [pendingOpen, setPendingOpen] = useState(true);
  const [txList, setTxList] = useState(ALL_TX);

  const filtered = txList.filter((tx) => {
    const matchCat = cat === 'All' || tx.category === cat;
    const matchQuery = tx.title.toLowerCase().includes(query.toLowerCase());
    return matchCat && matchQuery;
  });

  return (
    <div className="bg-[#f3f4f6] text-slate-900 pb-12">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 space-y-5">
        <section className="bank-card rounded-[28px] p-6 sm:p-7 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div className="flex items-center gap-2.5">
              <div className="w-10 h-10 rounded-full bg-slate-100 text-[#103b1d] flex items-center justify-center">
                <Receipt className="w-5 h-5" />
              </div>
              <div>
                <div className="text-xs font-medium text-slate-400">Account Statement</div>
                <h1 className="text-lg font-semibold text-slate-900">All Transactions</h1>
              </div>
            </div>

            <div className="relative w-full sm:w-64">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search merchant or income..."
                className="w-full pl-9 pr-4 py-2 rounded-full bg-slate-100 border border-slate-200/80 text-xs text-slate-900 focus:outline-none focus:border-[#103b1d]"
              />
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            {['All', 'Income', 'Shopping', 'Subscriptions'].map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setCat(c)}
                className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition cursor-pointer ${
                  cat === c ? 'bg-[#b4f15f] text-slate-900' : 'bg-slate-100 text-slate-600 hover:text-slate-900'
                }`}
              >
                {c}
              </button>
            ))}
          </div>

          {pendingOpen && (
            <div className="rounded-2xl border border-slate-200 bg-slate-50/70 p-3.5 flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-full bg-white border border-slate-200 flex items-center justify-center text-xs font-bold">
                  ▲
                </div>
                <div>
                  <div className="text-xs font-semibold text-slate-900">Asivest Subscriptions $300</div>
                  <div className="text-[11px] font-medium text-orange-500">Payment confirmation required</div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setPendingOpen(false);
                    setTxList((prev) => [
                      { id: 'pending', title: 'Asivest Subscriptions', category: 'Subscriptions', time: 'Just now', amount: '-$300.00', positive: false, glyph: '▲', bg: 'bg-amber-50 text-amber-700' },
                      ...prev,
                    ]);
                  }}
                  className="w-8 h-8 rounded-full bg-[#b4f15f] hover:bg-[#a3e649] text-slate-900 flex items-center justify-center cursor-pointer"
                >
                  <Check className="w-4 h-4 stroke-[2.5]" />
                </button>
                <button
                  type="button"
                  onClick={() => setPendingOpen(false)}
                  className="w-8 h-8 rounded-full bg-white border border-slate-200 hover:bg-slate-100 text-slate-600 flex items-center justify-center cursor-pointer"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
          )}

          <div className="divide-y divide-slate-100">
            {filtered.map((tx) => (
              <div key={tx.id} className="py-3 flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center text-sm font-bold ${tx.bg}`}>
                    {tx.glyph}
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-slate-900">{tx.title}</div>
                    <div className="text-xs text-slate-400">{tx.time} · {tx.category}</div>
                  </div>
                </div>
                <div className={`text-sm font-semibold tabular-nums ${tx.positive ? 'text-emerald-600' : 'text-rose-500'}`}>
                  {tx.amount}
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}
