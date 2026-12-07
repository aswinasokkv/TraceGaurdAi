import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Landmark, ArrowRight } from 'lucide-react';
import { api, setAuthSession } from '../services/api';

export default function LoginPage({ setUser }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const res = await api.login({ username, password });
      setAuthSession(res.access_token, res.user);
      setUser(res.user);
      navigate(res.user.role === 'admin' ? '/admin' : '/dashboard');
    } catch (err) {
      setError(err.message || 'Sign in failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[75vh] bg-gradient-to-b from-sky-50 to-white flex items-center justify-center px-4 py-12">
      <div className="bank-card max-w-md w-full rounded-3xl p-8 space-y-6">
        <div className="space-y-1.5">
          <div className="w-11 h-11 rounded-2xl bg-sky-500 text-white flex items-center justify-center mb-3 shadow-sm">
            <Landmark className="w-5 h-5" />
          </div>
          <h1 className="text-2xl font-bold text-slate-900">ApexTrust Online Banking</h1>
          <p className="text-xs text-slate-500">
            Sign in to view balances and initiate wire transfers. Protected silently by TRACEGUARD AI—passwords are never logged.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Customer ID or Email</label>
            <input
              type="text"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="analyst@traceguard.local"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-sm text-slate-900 focus:outline-none focus:border-sky-500"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1.5">Banking Password</label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••••••"
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 border border-slate-200 text-sm text-slate-900 focus:outline-none focus:border-sky-500"
            />
          </div>

          {error && <p className="text-xs text-rose-600 bg-rose-50 border border-rose-200 rounded-xl p-2.5">{error}</p>}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-full bg-slate-950 hover:bg-slate-800 text-white font-semibold text-sm flex items-center justify-center gap-2 transition cursor-pointer disabled:opacity-60"
          >
            {loading ? 'Authenticating...' : 'Sign In'}
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <p className="text-xs text-center text-slate-500">
          New to ApexTrust?{' '}
          <Link to="/register" className="text-sky-600 hover:text-sky-700 font-semibold">
            Open an account
          </Link>
        </p>
      </div>
    </div>
  );
}
