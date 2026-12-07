import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Landmark, ShieldCheck, Activity, LogOut, User as UserIcon } from 'lucide-react';
import { clearAuthSession } from '../services/api';

export default function Navbar({ user, setUser, sessionState }) {
  const location = useLocation();
  const navigate = useNavigate();
  const isAdminRoute = location.pathname.startsWith('/admin');
  const isHome = location.pathname === '/';

  const navLink = (to, label) => {
    const active = location.pathname === to;
    if (isAdminRoute) {
      return (
        <Link
          to={to}
          className={`px-3 py-1.5 rounded-full text-sm font-medium transition ${
            active
              ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30'
              : 'text-slate-300 hover:text-white hover:bg-slate-800/60'
          }`}
        >
          {label}
        </Link>
      );
    }
    if (isHome) {
      return (
        <Link
          to={to}
          className={`px-3 py-1.5 rounded-full text-sm font-medium transition ${
            active
              ? 'bg-white/25 text-white'
              : 'text-white/90 hover:text-white hover:bg-white/15'
          }`}
        >
          {label}
        </Link>
      );
    }
    return (
      <Link
        to={to}
        className={`px-3 py-1.5 rounded-full text-sm font-medium transition ${
          active
            ? 'bg-sky-50 text-sky-700 border border-sky-200'
            : 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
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

  return (
    <header
      className={`sticky top-0 z-40 transition-colors ${
        isAdminRoute
          ? 'bg-[#060b18]/95 border-b border-slate-800 text-white backdrop-blur-md'
          : isHome
          ? 'bg-[#0284c7]/85 border-b border-white/15 text-white backdrop-blur-md'
          : 'bg-white/95 border-b border-slate-200 text-slate-900 backdrop-blur-md'
      }`}
    >
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2.5">
          <div
            className={`w-9 h-9 rounded-xl flex items-center justify-center shadow-sm ${
              isAdminRoute || isHome
                ? 'bg-white text-sky-600'
                : 'bg-sky-500 text-white'
            }`}
          >
            <Landmark className="w-5 h-5" />
          </div>
          <div className="flex items-center gap-2">
            <span className={`font-bold tracking-tight text-lg ${isAdminRoute || isHome ? 'text-white' : 'text-slate-900'}`}>
              ApexTrust
            </span>
            <span
              className={`hidden sm:inline-flex items-center gap-1 text-[10px] uppercase tracking-wider font-semibold px-2 py-0.5 rounded-full ${
                isAdminRoute
                  ? 'bg-cyan-500/15 text-cyan-300 border border-cyan-500/25'
                  : isHome
                  ? 'bg-white/20 text-white border border-white/30'
                  : 'bg-sky-50 text-sky-700 border border-sky-200'
              }`}
            >
              <ShieldCheck className="w-3 h-3" />
              TRACEGUARD
            </span>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-1">
          {navLink('/', 'Personal Banking')}
          {navLink('/about', 'Security')}
          {navLink('/resources', 'Bank Vault')}
          {user && navLink('/dashboard', 'My Accounts')}
          {user?.role === 'admin' && navLink('/admin', 'SOC Console')}
        </nav>

        <div className="flex items-center gap-2.5">
          <div
            title="TRACEGUARD continuous behavioural shield active"
            className={`hidden lg:flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-full border ${
              isAdminRoute
                ? 'border-slate-700 bg-slate-900 text-slate-300'
                : isHome
                ? 'border-white/30 bg-white/15 text-white'
                : 'border-slate-200 bg-slate-50 text-slate-600'
            }`}
          >
            <Activity
              className={`w-3.5 h-3.5 ${
                sessionState?.status === 'BLOCKED'
                  ? 'text-rose-400'
                  : sessionState?.status === 'CHALLENGED'
                  ? 'text-amber-400'
                  : isHome
                  ? 'text-emerald-200'
                  : 'text-emerald-500'
              }`}
            />
            <span>
              {sessionState?.status === 'BLOCKED'
                ? 'Restricted'
                : sessionState?.status === 'CHALLENGED'
                ? 'Verify'
                : 'Protected'}
            </span>
          </div>

          {user ? (
            <div className="flex items-center gap-2">
              <span className={`text-xs hidden sm:inline ${isAdminRoute || isHome ? 'text-white/90' : 'text-slate-700'}`}>
                <UserIcon className="w-3.5 h-3.5 inline mr-1" />
                {user.username}
              </span>
              <button
                onClick={handleLogout}
                className={`flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-full font-medium transition cursor-pointer ${
                  isAdminRoute
                    ? 'bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700'
                    : 'bg-slate-950 hover:bg-slate-800 text-white'
                }`}
              >
                <LogOut className="w-3.5 h-3.5" />
                Sign Out
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/login"
                className={`text-sm font-medium px-3 py-1.5 rounded-full transition ${
                  isHome ? 'text-white hover:bg-white/15' : 'text-slate-700 hover:text-slate-950'
                }`}
              >
                Online Banking
              </Link>
              <Link
                to="/register"
                className="text-xs sm:text-sm font-semibold bg-slate-950 hover:bg-slate-800 text-white px-4 py-2 rounded-full shadow-sm transition"
              >
                Get Started Today
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
