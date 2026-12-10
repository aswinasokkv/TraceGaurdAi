import React, { useEffect, useState } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import Navbar from './components/Navbar';
import FloatingSimulator from './components/FloatingSimulator';
import AccessRestricted from './components/AccessRestricted';
import DetectionPopup from './components/DetectionPopup';
import HomePage from './pages/HomePage';
import AboutPage from './pages/AboutPage';
import WealthPage from './pages/WealthPage';
import CardsPage from './pages/CardsPage';
import ToolsPage from './pages/ToolsPage';
import TransactionsPage from './pages/TransactionsPage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import UserDashboardPage from './pages/UserDashboardPage';
import ProtectedResourcesPage from './pages/ProtectedResourcesPage';
import AdminDashboard from './dashboard/AdminDashboard';
import SessionDetailPage from './dashboard/SessionDetailPage';
import { getStoredUser } from './services/api';
import { behaviourTracker } from './trackers/behaviourTracker';

function AppShell() {
  const [user, setUser] = useState(() => getStoredUser());
  const [sessionState, setSessionState] = useState(behaviourTracker.lastStatus);
  const location = useLocation();
  const isAdminRoute = location.pathname.startsWith('/admin');

  useEffect(() => {
    behaviourTracker.init();
    const unsub = behaviourTracker.subscribe(setSessionState);
    return () => {
      unsub();
    };
  }, []);

  useEffect(() => {
    behaviourTracker.recordNavigation(location.pathname);
  }, [location.pathname]);

  const isSiteBlocked = !isAdminRoute && sessionState?.status === 'BLOCKED';

  useEffect(() => {
    if (!isSiteBlocked) return;
    const params = new URLSearchParams();
    if (sessionState?.session_id) params.set('session', sessionState.session_id);
    if (sessionState?.trust_score !== undefined) params.set('trust', String(sessionState.trust_score));
    if (sessionState?.detection_reason) params.set('reason', sessionState.detection_reason);
    if (sessionState?.block_until) params.set('until', String(sessionState.block_until));
    const timer = window.setTimeout(() => {
      window.location.replace(`/blocked.html?${params.toString()}`);
    }, 450);
    return () => window.clearTimeout(timer);
  }, [isSiteBlocked, sessionState?.session_id, sessionState?.trust_score, sessionState?.detection_reason, sessionState?.block_until]);

  return (
    <div
      className={`min-h-screen flex flex-col ${
        isAdminRoute ? 'bg-[#060b18] text-slate-100' : 'bg-[#f3f4f6] text-slate-900'
      }`}
    >
      <Navbar user={user} setUser={setUser} sessionState={sessionState} />

      {!isAdminRoute && <DetectionPopup sessionState={sessionState} />}

      {/* Entire-page lockdown overlay when a bot session is detected */}
      {isSiteBlocked && (
        <AccessRestricted
          sessionId={sessionState?.session_id}
          reason={sessionState?.detection_reason}
          trustScore={sessionState?.trust_score}
          blockUntil={sessionState?.block_until}
        />
      )}

      <main className="flex-1">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/wealth" element={<WealthPage />} />
          <Route path="/cards" element={<CardsPage />} />
          <Route path="/tools" element={<ToolsPage />} />
          <Route path="/transactions" element={<TransactionsPage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/login" element={<LoginPage setUser={setUser} />} />
          <Route path="/register" element={<RegisterPage setUser={setUser} />} />
          <Route path="/dashboard" element={<UserDashboardPage user={user} sessionState={sessionState} />} />
          <Route path="/resources" element={<ProtectedResourcesPage sessionState={sessionState} />} />
          <Route path="/simulator" element={<Navigate to="/" replace />} />
          <Route path="/admin" element={<AdminDashboard user={user} />} />
          <Route path="/admin/sessions/:sessionId" element={<SessionDetailPage />} />
        </Routes>
      </main>

      {!isAdminRoute && <FloatingSimulator sessionState={sessionState} />}

      <footer
        className={`py-4 text-center text-xs ${
          isAdminRoute
            ? 'border-t border-slate-800/70 text-slate-500'
            : 'text-slate-400 bg-[#f3f4f6]'
        }`}
      >
        Protected by TRACEGUARD AI Multimodal Fraud Shield · Zero Keystroke Content Logging
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  );
}
