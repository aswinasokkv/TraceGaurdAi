import React, { useState } from 'react';
import { Check, ChevronLeft, ChevronRight, Mail } from 'lucide-react';

const TICKER_ITEMS = [
  { title: 'Treasury Yield', time: '4.56 pm', party: 'FedWire Desk', amount: '$400.15' },
  { title: 'Salary Payment', time: '09.00 am', party: 'Meridian Corp', amount: '$5,000.00' },
  { title: 'Cloud Billing', time: '2.30 pm', party: 'Apex Cloud', amount: '$284.10' },
  { title: 'Apple Store', time: '11.15 am', party: 'Cupertino', amount: '$1,240.00' },
  { title: 'Index Dividend', time: '6.10 pm', party: 'Vanguard ETF', amount: '$542.80' },
];

export default function SmartCardShowcase({ holderName = 'Siburian' }) {
  const [email, setEmail] = useState('');
  const [subscribed, setSubscribed] = useState(false);
  const [offset, setOffset] = useState(0);

  const handleSubscribe = (e) => {
    e.preventDefault();
    if (!email.trim()) return;
    setSubscribed(true);
    setEmail('');
    window.setTimeout(() => setSubscribed(false), 3500);
  };

  const visibleItems = [0, 1, 2].map(
    (i) => TICKER_ITEMS[(offset + i) % TICKER_ITEMS.length]
  );

  return (
    <section className="rounded-[28px] bg-gradient-to-br from-[#0b2412] via-[#103b1d] to-[#081c0e] text-white p-6 sm:p-10 shadow-xl border border-[#1f5e31]/60 overflow-hidden relative space-y-8">
      {/* Main Split: Copy + Email Pill (Left) | Stacked Tilted Glass Cards + Lime Orb (Right) */}
      <div className="grid lg:grid-cols-12 gap-8 items-center">
        <div className="lg:col-span-6 space-y-5 relative z-10">
          <div className="text-xs font-medium text-[#b4f15f] tracking-wide">
            Your finances in your pocket
          </div>
          <h2 className="text-3xl sm:text-4xl font-bold tracking-tight leading-[1.15] text-white">
            Smart banking for
            <br />
            your transaction
          </h2>
          <p className="text-sm text-emerald-100/75 max-w-md leading-relaxed">
            Increase your financial performance and take every transfer to the next level with continuous TRACEGUARD protection.
          </p>

          <form
            onSubmit={handleSubscribe}
            className="flex items-center max-w-md rounded-full bg-white/10 border border-white/20 p-1.5 backdrop-blur-md"
          >
            <Mail className="w-4 h-4 text-emerald-200/70 ml-3 mr-2 shrink-0" />
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Input your email"
              className="flex-1 bg-transparent text-xs sm:text-sm text-white placeholder:text-emerald-100/50 focus:outline-none min-w-0 px-1"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-full bg-[#b4f15f] hover:bg-[#a3e649] text-[#103b1d] text-xs font-bold flex items-center gap-1.5 transition cursor-pointer shrink-0"
            >
              {subscribed ? (
                <>
                  <Check className="w-3.5 h-3.5 stroke-[2.5]" />
                  Subscribed
                </>
              ) : (
                'Subscribe'
              )}
            </button>
          </form>
        </div>

        {/* Stacked Tilted Glass Cards */}
        <div className="lg:col-span-6 relative flex items-center justify-center min-h-[260px] py-4">
          {/* Glowing Lime/Emerald Backdrop Orb */}
          <div
            aria-hidden="true"
            className="w-56 h-56 rounded-full bg-gradient-to-tr from-[#a8ed57] via-[#b4f15f] to-emerald-300 opacity-85 blur-[1px] absolute right-8 sm:right-16 top-1/2 -translate-y-1/2 animate-gentle-pulse"
          />

          {/* Back Tilted Card */}
          <div className="w-72 sm:w-80 h-44 rounded-[22px] bg-white/10 backdrop-blur-md border border-white/25 p-5 flex flex-col justify-between shadow-2xl -rotate-12 -translate-y-8 -translate-x-4 relative z-10 transition-transform duration-500 hover:-rotate-6">
            <div className="flex items-center justify-between">
              <span className="text-sm font-extrabold tracking-wider text-white/90">VISA</span>
              <div className="flex -space-x-2">
                <span className="w-6 h-6 rounded-full bg-[#b4f15f]/90" />
                <span className="w-6 h-6 rounded-full bg-emerald-400/80" />
              </div>
            </div>
            <div className="flex items-end justify-between text-xs text-white/85">
              <span className="font-mono tracking-wider">•••• 9556 8008 8300</span>
              <span className="font-mono text-[11px]">01/25</span>
            </div>
          </div>

          {/* Front Tilted Glass Card */}
          <div className="w-72 sm:w-80 h-44 rounded-[22px] bg-gradient-to-br from-white/20 via-white/10 to-[#b4f15f]/20 backdrop-blur-xl border border-white/30 p-5 flex flex-col justify-between shadow-2xl rotate-6 translate-y-8 translate-x-4 absolute z-20 animate-float-slow">
            <div className="flex items-center justify-between">
              <span className="text-sm font-extrabold tracking-wider text-white">VISA</span>
              <div className="flex -space-x-2">
                <span className="w-6 h-6 rounded-full bg-[#b4f15f]" />
                <span className="w-6 h-6 rounded-full bg-emerald-400/85" />
              </div>
            </div>

            <div>
              <div className="text-[9px] uppercase tracking-widest text-emerald-100/70">
                Card Number
              </div>
              <div className="font-mono text-sm sm:text-base font-semibold tracking-wider text-white mt-0.5">
                4804 9556 8008 8300
              </div>
            </div>

            <div className="flex items-end justify-between">
              <div>
                <div className="text-[9px] uppercase tracking-widest text-emerald-100/70">
                  Card Holder Name
                </div>
                <div className="text-xs font-semibold tracking-wide uppercase text-white mt-0.5">
                  {holderName}
                </div>
              </div>
              <span className="font-mono text-xs text-white/90">01/25</span>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom Interactive Pill Carousel */}
      <div className="flex items-center gap-3 pt-2 relative z-10">
        <button
          type="button"
          onClick={() =>
            setOffset((o) => (o - 1 + TICKER_ITEMS.length) % TICKER_ITEMS.length)
          }
          aria-label="Previous transactions"
          className="w-9 h-9 rounded-full bg-white/10 hover:bg-[#b4f15f] hover:text-[#103b1d] text-white flex items-center justify-center transition cursor-pointer shrink-0"
        >
          <ChevronLeft className="w-4 h-4" />
        </button>

        <div className="grid sm:grid-cols-3 gap-3 flex-1">
          {visibleItems.map((item) => (
            <div
              key={item.title}
              className="rounded-2xl bg-white/10 hover:bg-white/15 border border-white/15 px-4 py-3 flex items-center justify-between gap-3 transition backdrop-blur-xs"
            >
              <div className="min-w-0">
                <div className="text-xs font-semibold text-white truncate">{item.title}</div>
                <div className="flex items-center gap-3 text-[11px] text-emerald-100/70 mt-1">
                  <span>{item.time}</span>
                  <span className="truncate">{item.party}</span>
                </div>
              </div>
              <span className="text-xs font-bold text-[#b4f15f] tabular-nums shrink-0">
                {item.amount}
              </span>
            </div>
          ))}
        </div>

        <button
          type="button"
          onClick={() => setOffset((o) => (o + 1) % TICKER_ITEMS.length)}
          aria-label="Next transactions"
          className="w-9 h-9 rounded-full bg-white/10 hover:bg-[#b4f15f] hover:text-[#103b1d] text-white flex items-center justify-center transition cursor-pointer shrink-0"
        >
          <ChevronRight className="w-4 h-4" />
        </button>
      </div>
    </section>
  );
}
