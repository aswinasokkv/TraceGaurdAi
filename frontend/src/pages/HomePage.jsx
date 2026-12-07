import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  CheckCircle2,
  ChevronDown,
  Play,
  Send,
  ShieldCheck,
  Star,
  TrendingUp,
  UserCheck,
} from 'lucide-react';
import { Area, AreaChart, ResponsiveContainer } from 'recharts';

const SPARK_DATA = [
  { d: 'Mon', v: 1850 },
  { d: 'Tue', v: 2120 },
  { d: 'Wed', v: 1960 },
  { d: 'Thu', v: 2380 },
  { d: 'Fri', v: 2290 },
  { d: 'Sat', v: 2568 },
];

const FAQS = [
  {
    q: 'How does sending a bank transfer stay protected without CAPTCHAs?',
    a: 'TRACEGUARD continuously validates cursor motion, scrolling, and keystroke timing in the background. Genuine customers transfer funds with zero interruptions while automated scripts are blocked server-side.',
  },
  {
    q: 'Does ApexTrust record my password or typed characters?',
    a: 'Never. Only millisecond timing intervals (key-hold duration and flight time) and cursor coordinates are evaluated by our AI security engine.',
  },
  {
    q: 'Can I watch a live simulation of a Human vs Bot on this site?',
    a: 'Yes! Open the Live Simulation tab to watch an animated visitor scroll, enter banking details, get scored in real time, and see bots blocked automatically.',
  },
  {
    q: 'What happens if a suspicious session needs verification?',
    a: 'Medium-risk sessions receive a quick behavioural step-up check rather than locking out legitimate users immediately.',
  },
];

export default function HomePage() {
  const [openFaq, setOpenFaq] = useState(0);

  return (
    <div className="bg-white text-slate-900">
      {/* 1. Sky-Blue Gradient Hero matching reference */}
      <section className="sky-hero-bg pt-12 pb-16 px-4 sm:px-6 lg:px-8 overflow-hidden">
        <div className="max-w-5xl mx-auto text-center space-y-5">
          <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-white/25 backdrop-blur-sm border border-white/40 text-white text-xs font-medium shadow-sm">
            <ShieldCheck className="w-3.5 h-3.5" />
            Always connected, protected by TRACEGUARD AI
          </div>

          <h1 className="text-4xl sm:text-6xl font-bold tracking-tight text-white drop-shadow-sm leading-[1.1]">
            Simplify Your Finances,
            <br />
            Amplify Your Wealth
          </h1>

          <p className="text-white/90 text-sm sm:text-base max-w-xl mx-auto">
            Tools, insights, and silent zero-CAPTCHA behavioural fraud protection for every step of your digital banking journey.
          </p>

          <div className="flex flex-wrap justify-center gap-3 pt-1">
            <Link
              to="/resources"
              className="px-6 py-2.5 rounded-full bg-slate-950 hover:bg-slate-800 text-white text-sm font-semibold shadow-lg transition flex items-center gap-2"
            >
              Open Bank Vault
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link
              to="/login"
              className="px-6 py-2.5 rounded-full bg-white hover:bg-sky-50 text-sky-700 text-sm font-semibold shadow-md transition flex items-center gap-2"
            >
              <Play className="w-4 h-4 fill-sky-600" />
              Online Banking Sign In
            </Link>
          </div>

          {/* Centered Mobile Banking Mockup + Floating Cards */}
          <div className="relative max-w-3xl mx-auto pt-10 pb-2">
            {/* 500+ Reviews Badge (Left) */}
            <div className="hidden md:flex flex-col items-start bg-white/95 backdrop-blur-md rounded-2xl p-3.5 shadow-xl border border-white text-left absolute left-0 bottom-16 z-20 w-44">
              <div className="flex items-center gap-0.5 text-emerald-500 mb-1">
                {[1, 2, 3, 4, 5].map((s) => (
                  <Star key={s} className="w-3.5 h-3.5 fill-emerald-500" />
                ))}
              </div>
              <div className="text-xl font-extrabold text-slate-900 leading-none">500+</div>
              <div className="text-[10px] font-medium text-slate-500 mt-1">5-STAR CUSTOMER REVIEW</div>
            </div>

            {/* Floating Balance Pill (Left Top) */}
            <div className="hidden sm:block bg-white rounded-2xl px-4 py-3 shadow-xl border border-slate-100 text-left absolute left-6 sm:left-16 top-28 z-20">
              <div className="text-[10px] text-slate-400 font-medium">Treasury Liquidity</div>
              <div className="text-lg font-bold text-slate-900">$58,144.00</div>
              <div className="text-[10px] text-emerald-600 font-semibold">+4.65% APY Active</div>
            </div>

            {/* Phone Frame */}
            <div className="mx-auto w-[285px] sm:w-[310px] rounded-[2.4rem] bg-slate-950 p-2.5 shadow-2xl border-4 border-slate-900 relative z-10">
              <div className="bg-white rounded-[1.9rem] p-4 space-y-4 text-left">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-7 h-7 rounded-full bg-sky-100 text-sky-700 font-bold text-xs flex items-center justify-center">
                      RF
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-400">Verified Customer</div>
                      <div className="text-xs font-bold text-slate-900">Robert Fox</div>
                    </div>
                  </div>
                  <span className="px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-600 text-[10px] font-semibold">
                    Shield Active
                  </span>
                </div>

                <div className="flex gap-2">
                  <Link
                    to="/resources"
                    className="flex-1 py-2 rounded-xl bg-sky-500 text-white text-xs font-semibold text-center flex items-center justify-center gap-1"
                  >
                    <Send className="w-3 h-3" />
                    Transfer
                  </Link>
                  <Link
                    to="/login"
                    className="flex-1 py-2 rounded-xl bg-slate-100 text-slate-800 text-xs font-semibold text-center"
                  >
                    Sign In
                  </Link>
                </div>

                <div className="rounded-2xl bg-slate-50 border border-slate-100 p-3.5">
                  <div className="text-[10px] text-slate-400">Checking Account Balance</div>
                  <div className="text-2xl font-extrabold text-slate-900 mt-0.5">$34,000.00</div>
                </div>

                <div>
                  <div className="text-[10px] font-semibold text-slate-500 mb-2">Recent recipients</div>
                  <div className="flex items-center gap-2">
                    {['AM', 'SL', 'MK', 'JD'].map((init) => (
                      <div
                        key={init}
                        className="w-8 h-8 rounded-full bg-gradient-to-br from-sky-400 to-blue-600 text-white text-[10px] font-bold flex items-center justify-center"
                      >
                        {init}
                      </div>
                    ))}
                    <div className="w-8 h-8 rounded-full bg-slate-100 text-slate-600 text-xs font-bold flex items-center justify-center">
                      +
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Floating Verification Pill (Right) */}
            <div className="hidden sm:block bg-white rounded-2xl px-4 py-3 shadow-xl border border-slate-100 text-left absolute right-4 sm:right-12 bottom-20 z-20 max-w-[195px]">
              <div className="flex items-center gap-1.5 text-[11px] font-bold text-slate-900">
                <ShieldCheck className="w-4 h-4 text-emerald-500" />
                Bot Protection Verified
              </div>
              <div className="text-[10px] text-slate-500 mt-0.5">
                Mouse BiLSTM & Keyboard RF active silently
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 2. Partner Logos Strip */}
      <section className="max-w-5xl mx-auto px-4 py-8 text-center space-y-4">
        <div className="text-xs font-semibold text-slate-500">Trusted Financial & Security Partners</div>
        <div className="flex flex-wrap justify-center items-center gap-6 sm:gap-10 text-slate-400 font-bold text-sm tracking-wide">
          <span>ApexVault</span>
          <span>ClearLedger</span>
          <span className="text-sky-600">TRACEGUARD AI</span>
          <span>FedWire Direct</span>
          <span>MeridianPay</span>
        </div>
      </section>

      {/* 3. Three Sky-Blue Cards: Your Finances Success, Our Mission */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-10">
        <div className="text-center space-y-2 max-w-xl mx-auto">
          <span className="inline-block px-3 py-1 rounded-full bg-sky-50 text-sky-600 text-xs font-semibold border border-sky-100">
            Why choose us
          </span>
          <h2 className="text-3xl sm:text-4xl font-bold text-slate-900">
            Your Finances Success, Our Mission
          </h2>
          <p className="text-sm text-slate-500">
            Open an account, fund balances seamlessly, and transfer globally—protected by invisible AI fraud defence.
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          {/* Card 1 */}
          <div className="rounded-3xl bg-[#dbeafe]/70 border border-sky-200/80 p-5 flex flex-col justify-between space-y-5">
            <div className="bg-white rounded-2xl p-4 shadow-sm border border-sky-100 space-y-2.5">
              <div className="text-xs font-bold text-slate-800">Sign up</div>
              <div className="h-7 rounded-lg bg-slate-50 border border-slate-200 px-2.5 flex items-center text-[11px] text-slate-400">
                alex.morgan@apextrust.bank
              </div>
              <div className="h-7 rounded-lg bg-slate-50 border border-slate-200 px-2.5 flex items-center text-[11px] text-slate-400">
                ••••••••••••
              </div>
              <div className="h-7 rounded-lg bg-sky-500 text-white text-[11px] font-semibold flex items-center justify-center">
                Create Account
              </div>
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900">Sign up First</h3>
              <p className="text-xs text-slate-600 mt-1">
                With a user-friendly registration process, timing-only keyboard telemetry verifies human onboarding effortlessly.
              </p>
            </div>
          </div>

          {/* Card 2 */}
          <div className="rounded-3xl bg-[#dbeafe]/70 border border-sky-200/80 p-5 flex flex-col justify-between space-y-5">
            <div className="bg-white rounded-2xl p-4 shadow-sm border border-sky-100 space-y-2.5">
              <div className="flex justify-between items-center text-xs">
                <span className="font-semibold text-slate-500">USD</span>
                <span className="font-mono font-bold text-slate-900">$48,290.50</span>
              </div>
              <div className="flex justify-between items-center text-xs pt-2 border-t border-slate-100">
                <span className="font-semibold text-slate-500">EUR</span>
                <span className="font-mono font-bold text-slate-900">€18,450.00</span>
              </div>
              <div className="flex justify-between items-center text-xs pt-2 border-t border-slate-100">
                <span className="font-semibold text-slate-500">GBP</span>
                <span className="font-mono font-bold text-slate-900">£12,920.00</span>
              </div>
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900">Create a Balance account</h3>
              <p className="text-xs text-slate-600 mt-1">
                Multi-currency checking & high-yield reserves guarded continuously by server-side active defence.
              </p>
            </div>
          </div>

          {/* Card 3 */}
          <div className="rounded-3xl bg-[#dbeafe]/70 border border-sky-200/80 p-5 flex flex-col justify-between space-y-5">
            <div className="bg-white rounded-2xl p-4 shadow-sm border border-sky-100 text-center space-y-2">
              <div className="text-2xl font-extrabold text-slate-900">$99.00</div>
              <div className="text-xs font-semibold text-slate-600">Instant Wire & Request</div>
              <div className="inline-block px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 text-[10px] font-semibold">
                Zero-CAPTCHA Verified
              </div>
            </div>
            <div>
              <h3 className="text-base font-bold text-slate-900">Send money in 10 seconds</h3>
              <p className="text-xs text-slate-600 mt-1">
                Execute instant transfers while TRACEGUARD blocks automated bot scripts before funds ever move.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Split Feature 1: Recent Transaction Sparkline */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 grid md:grid-cols-2 gap-10 items-center">
        <div className="space-y-5">
          <span className="inline-block px-3 py-1 rounded-full bg-sky-50 text-sky-600 text-xs font-semibold border border-sky-100">
            Get Started
          </span>
          <h2 className="text-3xl font-bold text-slate-900">Don&apos;t just take our word for it</h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            See real-time spending insights, continuous account protection, and live human-vs-bot attack simulation directly inside ApexTrust.
          </p>
          <div className="inline-flex flex-col gap-3 p-4 rounded-2xl bg-sky-50/70 border border-sky-100">
            <div className="text-xs font-semibold text-slate-700">150+ protected banking institutions</div>
            <div className="flex items-center gap-2">
              {['RF', 'AM', 'KL', 'TR'].map((a) => (
                <div
                  key={a}
                  className="w-8 h-8 rounded-full bg-sky-600 text-white text-xs font-bold flex items-center justify-center border-2 border-white"
                >
                  {a}
                </div>
              ))}
            </div>
            <Link
              to="/resources"
              className="px-4 py-2 rounded-full bg-slate-950 text-white text-xs font-semibold w-fit hover:bg-slate-800 transition"
            >
              Open Bank Vault
            </Link>
          </div>
        </div>

        <div className="rounded-3xl bg-gradient-to-br from-sky-100 to-blue-50 p-6 border border-sky-200/70">
          <div className="bg-white rounded-2xl p-5 shadow-md space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-xs text-slate-400">Recent transaction volume</div>
                <div className="text-2xl font-extrabold text-slate-900">2,568 USD</div>
              </div>
              <span className="px-2.5 py-1 rounded-full bg-sky-50 text-sky-600 text-xs font-semibold flex items-center gap-1">
                <TrendingUp className="w-3.5 h-3.5" />
                Verified
              </span>
            </div>
            <div className="h-36">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={SPARK_DATA}>
                  <Area type="monotone" dataKey="v" stroke="#0ea5e9" strokeWidth={2.5} fill="#bae6fd" fillOpacity={0.55} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Split Feature 2: Smart Features Designed for Financial Security */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 grid md:grid-cols-2 gap-10 items-center">
        <div className="rounded-3xl bg-slate-100 p-6 border border-slate-200 order-2 md:order-1">
          <div className="bg-white rounded-2xl p-6 shadow-md space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <div className="w-10 h-10 rounded-xl bg-sky-500 text-white flex items-center justify-center">
                  <UserCheck className="w-5 h-5" />
                </div>
                <div>
                  <div className="text-sm font-bold text-slate-900">TRACEGUARD Fraud Shield</div>
                  <div className="text-xs text-slate-500">Multimodal Real-Time Protection</div>
                </div>
              </div>
              <span className="text-xs font-bold text-emerald-600 bg-emerald-50 px-2.5 py-1 rounded-full">
                Active
              </span>
            </div>
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="p-3 rounded-xl bg-sky-50">
                <div className="text-lg font-extrabold text-sky-700">99.1%</div>
                <div className="text-[10px] text-slate-500">Mouse BiLSTM</div>
              </div>
              <div className="p-3 rounded-xl bg-sky-50">
                <div className="text-lg font-extrabold text-sky-700">100%</div>
                <div className="text-[10px] text-slate-500">Keyboard RF</div>
              </div>
              <div className="p-3 rounded-xl bg-sky-50">
                <div className="text-lg font-extrabold text-sky-700">0.14ms</div>
                <div className="text-[10px] text-slate-500">Fusion Latency</div>
              </div>
            </div>
          </div>
        </div>

        <div className="space-y-4 order-1 md:order-2">
          <span className="inline-block px-3 py-1 rounded-full bg-sky-50 text-sky-600 text-xs font-semibold border border-sky-100">
            Watch Your Money Work
          </span>
          <h2 className="text-3xl font-bold text-slate-900">
            Smart Features Designed for Financial Security
          </h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            Seamless account protection that evaluates cursor neuromotor dynamics and keystroke rhythm without ever recording sensitive credentials.
          </p>
          <ul className="space-y-2.5 text-sm text-slate-700">
            {[
              'Zero-CAPTCHA human verification in the background',
              'Instant server-side blocking for scripted transfer bots',
              'Live SOC security dashboard with WebSocket alerts',
            ].map((item) => (
              <li key={item} className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-sky-500 shrink-0" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
          <div className="pt-2">
            <Link
              to="/register"
              className="inline-block px-5 py-2.5 rounded-full bg-slate-950 hover:bg-slate-800 text-white text-xs font-semibold transition"
            >
              Open an Account
            </Link>
          </div>
        </div>
      </section>

      {/* 6. Pricing / Account Tiers */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-10">
        <div className="text-center space-y-2">
          <span className="inline-block px-3 py-1 rounded-full bg-sky-50 text-sky-600 text-xs font-semibold border border-sky-100">
            Watch Your Money Work
          </span>
          <h2 className="text-3xl font-bold text-slate-900">Pick your best account plan</h2>
        </div>

        <div className="grid md:grid-cols-3 gap-6">
          {[
            { name: 'Free Plan', price: '$0', sub: 'Personal Checking & Shield', popular: false, feats: ['Zero monthly fees', 'Unlimited transfers', 'Zero-CAPTCHA login'] },
            { name: 'Pro Plan', price: '$25', sub: 'Private Wealth & 4.65% APY', popular: true, feats: ['Priority FedWire desk', 'Multi-currency accounts', 'Real-time anomaly alerts'] },
            { name: 'Enterprise Plan', price: '$??', sub: 'Institutional Treasury & SOC', popular: false, feats: ['Dedicated SOC console', 'Custom trust thresholds', 'Full PostgreSQL audit logs'] },
          ].map((plan) => (
            <div
              key={plan.name}
              className={`rounded-3xl p-6 border bg-white space-y-5 ${
                plan.popular ? 'border-sky-400 shadow-xl shadow-sky-100' : 'border-slate-200 shadow-sm'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold text-slate-900">{plan.name}</span>
                {plan.popular && (
                  <span className="px-2.5 py-0.5 rounded-full bg-sky-100 text-sky-700 text-[10px] font-bold">
                    Popular
                  </span>
                )}
              </div>
              <div>
                <span className="text-4xl font-extrabold text-slate-900">{plan.price}</span>
                <span className="text-xs text-slate-500"> / mo</span>
                <div className="text-xs text-slate-500 mt-1">{plan.sub}</div>
              </div>
              <Link
                to="/register"
                className={`block w-full py-2.5 rounded-full text-center text-xs font-semibold transition ${
                  plan.popular
                    ? 'bg-slate-950 text-white hover:bg-slate-800'
                    : 'bg-slate-100 text-slate-900 hover:bg-slate-200'
                }`}
              >
                Pick Plan
              </Link>
              <ul className="space-y-2 text-xs text-slate-600 pt-2 border-t border-slate-100">
                {plan.feats.map((f) => (
                  <li key={f} className="flex items-center gap-2">
                    <CheckCircle2 className="w-3.5 h-3.5 text-sky-500" />
                    {f}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* 7. FAQ Accordion */}
      <section className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-6">
        <div className="text-center space-y-2">
          <span className="inline-block px-3 py-1 rounded-full bg-sky-50 text-sky-600 text-xs font-semibold border border-sky-100">
            FAQ
          </span>
          <h2 className="text-3xl font-bold text-slate-900">Frequently asked questions</h2>
        </div>

        <div className="space-y-3">
          {FAQS.map((item, idx) => {
            const open = openFaq === idx;
            return (
              <div
                key={item.q}
                className={`rounded-2xl border transition ${
                  open ? 'bg-sky-50/90 border-sky-200' : 'bg-white border-slate-200'
                }`}
              >
                <button
                  type="button"
                  onClick={() => setOpenFaq(open ? -1 : idx)}
                  className="w-full px-5 py-4 flex items-center justify-between text-left text-sm font-semibold text-slate-900 cursor-pointer"
                >
                  <span>{item.q}</span>
                  <ChevronDown className={`w-4 h-4 text-slate-500 transition-transform ${open ? 'rotate-180' : ''}`} />
                </button>
                {open && <div className="px-5 pb-4 text-xs text-slate-600 leading-relaxed">{item.a}</div>}
              </div>
            );
          })}
        </div>
      </section>

      {/* 8. Bottom Sky-Blue CTA Banner */}
      <section className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pb-14">
        <div className="rounded-3xl bg-gradient-to-r from-[#0284c7] via-[#0ea5e9] to-[#38bdf8] p-8 sm:p-12 text-white flex flex-col md:flex-row items-center justify-between gap-6 shadow-xl">
          <div className="space-y-3 max-w-lg">
            <h2 className="text-2xl sm:text-3xl font-bold">
              Experience ApexTrust & TRACEGUARD Bot Defence Live
            </h2>
            <p className="text-sm text-white/90">
              Test human access in the Bank Vault or watch an automated bot attack get blocked step-by-step on screen.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              to="/login"
              className="px-5 py-2.5 rounded-full bg-slate-950 hover:bg-slate-800 text-white text-xs font-semibold transition"
            >
              Online Banking
            </Link>
            <Link
              to="/resources"
              className="px-5 py-2.5 rounded-full bg-white hover:bg-sky-50 text-sky-700 text-xs font-semibold transition"
            >
              Enter Bank Vault
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
