import React, { useCallback, useEffect, useState } from 'react';
import { Lock, ShieldCheck, RefreshCw, Send, Landmark } from 'lucide-react';
import { api } from '../services/api';
import { behaviourTracker } from '../trackers/behaviourTracker';
import AccessRestricted from '../components/AccessRestricted';
import ChallengeModal from '../components/ChallengeModal';

export default function ProtectedResourcesPage({ sessionState }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [blockedInfo, setBlockedInfo] = useState(null);
  const [challengeOpen, setChallengeOpen] = useState(false);
  const [recipient, setRecipient] = useState('US92-APEX-0041-8891');
  const [amount, setAmount] = useState('2500.00');
  const [transferNotice, setTransferNotice] = useState('');

  const loadResources = useCallback(async () => {
    setLoading(true);
    try {
      await behaviourTracker.flush();
      const res = await api.getProtectedResources();
      setData(res);
      setBlockedInfo(null);
      setChallengeOpen(false);
    } catch (err) {
      if (err.status === 403) {
        setBlockedInfo(err.data?.detail || { message: err.message });
      } else if (err.status === 428) {
        setChallengeOpen(true);
      } else {
        setBlockedInfo({ message: err.message });
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadResources();
  }, [loadResources]);

  const handleWireAuthorize = async (e) => {
    e.preventDefault();
    setTransferNotice('');
    try {
      await api.getProtectedResources();
      setTransferNotice(`Wire transfer of $${amount} to ${recipient} authorized for verified session ${data?.session_id}.`);
    } catch (err) {
      if (err.status === 403) {
        setBlockedInfo(err.data?.detail || { message: err.message });
      } else if (err.status === 428) {
        setChallengeOpen(true);
      }
    }
  };

  if (sessionState?.status === 'BLOCKED' || blockedInfo) {
    return (
      <AccessRestricted
        sessionId={blockedInfo?.session_id || sessionState?.session_id}
        reason={blockedInfo?.message || sessionState?.detection_reason}
        trustScore={blockedInfo?.trust_score ?? sessionState?.trust_score}
      />
    );
  }

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8">
      <ChallengeModal
        open={challengeOpen || sessionState?.status === 'CHALLENGED'}
        onVerified={() => {
          setChallengeOpen(false);
          loadResources();
        }}
        onBlocked={(info) => {
          setChallengeOpen(false);
          setBlockedInfo({
            session_id: sessionState?.session_id,
            message: 'Behavioural verification failed.',
            trust_score: info?.trust_score,
          });
        }}
      />

      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-[#103b1d] text-xs font-semibold uppercase tracking-wider">
            <Lock className="w-4 h-4" />
            Protected Banking Vault & Wire Desk
          </div>
          <h1 className="text-3xl font-bold text-slate-900 mt-1">Treasury Vault & Confidential Statements</h1>
        </div>
        <button
          onClick={loadResources}
          className="px-4 py-2 rounded-full bg-white hover:bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 flex items-center gap-2 self-start cursor-pointer"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Re-Verify Vault Session
        </button>
      </div>

      {loading ? (
        <div className="bank-card rounded-2xl p-10 text-center text-slate-500 text-sm">
          Verifying banking session integrity with TRACEGUARD security engine...
        </div>
      ) : data ? (
        <div className="space-y-6">
          <div className="rounded-2xl p-4 bg-emerald-50 border border-emerald-200 flex items-center justify-between text-xs">
            <div className="flex items-center gap-2 text-emerald-800">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span>
                Banking Vault Unlocked · Verified Human Session <strong className="font-mono">{data.session_id}</strong>
              </span>
            </div>
            <span className="text-slate-600">Account Holder: {data.authenticated_user}</span>
          </div>

          <form onSubmit={handleWireAuthorize} className="bank-card rounded-[28px] p-6 space-y-4">
            <div className="flex items-center gap-2 text-[#103b1d] text-sm font-bold">
              <Landmark className="w-4 h-4" />
              Instant FedWire / ACH Transfer Desk
            </div>
            <div className="grid sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Beneficiary IBAN / Routing</label>
                <input
                  type="text"
                  value={recipient}
                  onChange={(e) => setRecipient(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-900 font-mono"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Amount (USD)</label>
                <input
                  type="text"
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-900 font-mono"
                />
              </div>
              <div className="flex items-end">
                <button
                  type="submit"
                  className="w-full py-2.5 px-4 rounded-full bg-[#103b1d] hover:bg-[#0b2b14] text-white font-semibold text-xs flex items-center justify-center gap-1.5 cursor-pointer"
                >
                  <Send className="w-3.5 h-3.5" />
                  Authorize Wire Transfer
                </button>
              </div>
            </div>
            {transferNotice && (
              <div className="text-xs text-emerald-800 bg-emerald-50 border border-emerald-200 rounded-xl p-2.5">
                {transferNotice}
              </div>
            )}
          </form>

          <div className="grid md:grid-cols-3 gap-6">
            {data.resources.map((item) => (
              <div key={item.id} className="bank-card rounded-2xl p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-mono font-semibold text-sky-600">{item.id}</span>
                  <span className="text-[10px] font-semibold px-2.5 py-0.5 rounded-full bg-sky-50 text-sky-700 border border-sky-200">
                    {item.classification}
                  </span>
                </div>
                <h3 className="text-lg font-semibold text-slate-900">{item.title}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{item.summary}</p>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  );
}
