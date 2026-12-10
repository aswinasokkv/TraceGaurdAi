import React, { useEffect, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Bell, LogOut, Moon, Search, ShieldCheck, Sun } from 'lucide-react';
import { clearAuthSession } from '../services/api';

export default function Navbar({ user, setUser, sessionState }) {
  const location = useLocation();
  const navigate = useNavigate();
  const isAdminRoute = location.pathname.startsWith('/admin');
  const [dark, setDark] = useState(() => {
    try {
      return localStorage.getItem('tg_theme') === 'dark';
    } catch {
      return false;
    }
  });

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark);
    try {
      localStorage.setItem('tg_theme', dark ? 'dark' : 'light');
    } catch {
      // ignore storage errors
    }
  }, [dark]);

  const navTab = (to, label, alsoMatch = []) => {
    const active = location.pathname === to || alsoMatch.includes(location.pathname);
    if (isAdminRoute) {
      return (
        <Link
          to={to}
          className={`px-4 py-1.5 rounded-full text-sm font-medium transition ${
            active
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
              : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
          }`}
        >
          {label}
        </Link>
      );
    }
    return (
      <Link
        to={to}
        className={`px-4 py-1.5 rounded-full text-sm font-medium transition ${
          active
            ? 'bg-[#b4f15f] text-slate-900 font-semibold shadow-xs'
            : 'text-slate-500 hover:text-slate-900 hover:bg-white/80'
        }`}
      >
        {label}
      </Link>
    );
  };

  const handleLogout = () => {
    clearAuthSession();
    setUser(null);
    navigate('/');
  };

  const displayName = user?.username || 'Siburian';
  const initials = displayName.slice(0, 2).toUpperCase();
  const trustLabel =
    sessionState?.trust_score !== undefined
      ? Math.round(Number(sessionState.trust_score))
      : 85;

  return (
    <header
      className={`sticky top-0 z-40 transition-colors ${
        isAdminRoute
          ? 'bg-[#060b18]/95 border-b border-slate-800 text-white backdrop-blur-md'
          : 'bg-[#f3f4f6]/95 border-b border-slate-200/70 text-slate-900 backdrop-blur-md'
      }`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        <Link to="/" className="flex items-center gap-3 min-w-0 group">
          <div
            className={`w-9 h-9 rounded-full flex items-center justify-center text-xs font-bold shrink-0 shadow-xs transition-transform group-hover:scale-105 ${
              isAdminRoute
                ? 'bg-cyan-500 text-slate-950'
                : 'bg-gradient-to-br from-[#103b1d] to-[#1f5e31] text-[#b4f15f]'
            }`}
          >
            {initials}
          </div>
          <div className="flex items-center gap-2.5 truncate">
            <span
              className={`font-semibold tracking-tight text-base sm:text-lg truncate ${
                isAdminRoute ? 'text-white' : 'text-slate-900'
              }`}
            >
              Hello, {displayName}
            </span>
            <span
              title="TRACEGUARD continuous behavioural protection"
              className={`hidden xl:inline-flex items-center gap-1 text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                isAdminRoute
                  ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/25'
                  : sessionState?.status === 'BLOCKED'
                  ? 'bg-rose-100 text-rose-700'
                  : 'bg-white text-slate-600 border border-slate-200/80'
              }`}
            >
              <ShieldCheck className="w-3 h-3 text-emerald-600 animate-gentle-pulse" />
              TRACEGUARD
            </span>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {navTab('/', 'Overview', ['/dashboard'])}
          {navTab('/wealth', 'Wealth', ['/resources'])}
          {navTab('/cards', 'Cards')}
          {navTab('/tools', 'Tools', ['/about'])}
          {navTab('/transactions', 'Activity')}
          {user?.role === 'admin' && navTab('/admin', 'SOC')}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setDark((d) => !d)}
            aria-label={dark ? 'Switch to light theme' : 'Switch to dark theme'}
            title={dark ? 'Light Theme' : 'Dark Theme'}
            className={`group w-9 h-9 rounded-full flex items-center justify-center transition border cursor-pointer ${
              isAdminRoute
                ? 'bg-slate-900 border-slate-700 text-slate-300 hover:text-white'
                : 'bg-white border-slate-200/80 text-slate-700 hover:bg-slate-50 shadow-2xs dark:bg-[#19241f] dark:border-slate-700 dark:text-[#b4f15f]'
            }`}
          >
            {dark ? (
              <Sun className="w-4 h-4 transition-transform group-hover:rotate-45" />
            ) : (
              <Moon className="w-4 h-4 transition-transform group-hover:-rotate-12" />
            )}
          </button>

          <Link
            to="/transactions"
            aria-label="Search transactions"
            className={`group w-9 h-9 rounded-full flex items-center justify-center transition border ${
              isAdminRoute
                ? 'bg-slate-900 border-slate-700 text-slate-300 hover:text-white'
                : 'bg-white border-slate-200/80 text-slate-700 hover:bg-slate-50 shadow-2xs'
            }`}
          >
            <Search className="w-4 h-4 transition-transform group-hover:scale-110" />
          </Link>

          <Link
            to="/about"
            title={`Session Trust Score: ${trustLabel}/100`}
            className={`group h-9 px-3 rounded-full flex items-center gap-1.5 text-xs font-semibold transition border ${
              isAdminRoute
                ? 'bg-slate-900 border-slate-700 text-slate-200 hover:bg-slate-800'
                : 'bg-white border-slate-200/80 text-slate-800 hover:bg-slate-50 shadow-2xs'
            }`}
          >
            <Bell className="w-3.5 h-3.5 text-slate-600 transition-transform group-hover:-rotate-12" />
            <span>{trustLabel}</span>
          </Link>

          {user ? (
            <button
              type="button"
              onClick={handleLogout}
              className={`h-9 px-3.5 rounded-full text-xs font-semibold flex items-center gap-1.5 transition cursor-pointer ${
                isAdminRoute
                  ? 'bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700'
                  : 'bg-[#103b1d] hover:bg-[#0c2d16] text-white'
              }`}
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Sign Out</span>
            </button>
          ) : (
            <Link
              to="/login"
              className="h-9 px-4 rounded-full bg-[#103b1d] hover:bg-[#0c2d16] text-white text-xs font-semibold flex items-center transition"
            >
              Sign In
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
