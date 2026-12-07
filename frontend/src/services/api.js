/**
 * TRACEGUARD API & WebSocket Service (`frontend/src/services/api.js`)
 * Manages authentication tokens, session headers, protected resource calls,
 * and authenticated WebSocket connections for the Admin Security Dashboard.
 */

const API_BASE = '';

export function getSessionCredentials() {
  return {
    sessionId: sessionStorage.getItem('tg_session_id'),
    sessionToken: sessionStorage.getItem('tg_session_token'),
  };
}

export function setSessionCredentials(sessionId, sessionToken) {
  sessionStorage.setItem('tg_session_id', sessionId);
  sessionStorage.setItem('tg_session_token', sessionToken);
}

export function clearSessionCredentials() {
  sessionStorage.removeItem('tg_session_id');
  sessionStorage.removeItem('tg_session_token');
}

export function getAuthToken() {
  return localStorage.getItem('tg_jwt_token');
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem('tg_user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function setAuthSession(token, user) {
  localStorage.setItem('tg_jwt_token', token);
  localStorage.setItem('tg_user', JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem('tg_jwt_token');
  localStorage.removeItem('tg_user');
}

async function request(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };

  const jwt = getAuthToken();
  if (jwt) {
    headers['Authorization'] = `Bearer ${jwt}`;
  }

  const { sessionId, sessionToken } = getSessionCredentials();
  if (sessionId && sessionToken) {
    headers['X-Session-Id'] = sessionId;
    headers['X-Session-Token'] = sessionToken;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data?.detail?.message || data?.detail || `HTTP ${res.status}`);
    err.status = res.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  startSession: (consentAcknowledged = true) =>
    request('/api/session/start', {
      method: 'POST',
      body: JSON.stringify({
        consent_acknowledged: consentAcknowledged,
        user_agent: navigator.userAgent,
      }),
    }),

  sendBehaviourEvents: (events, triggerPredict = true) =>
    request('/api/behaviour/events', {
      method: 'POST',
      body: JSON.stringify({ events, trigger_predict: triggerPredict }),
    }),

  getSessionStatus: () => request('/api/session/status'),

  verifySession: (verificationEvents) =>
    request('/api/session/verify', {
      method: 'POST',
      body: JSON.stringify({ verification_events: verificationEvents }),
    }),

  endSession: () => request('/api/session/end', { method: 'POST' }),

  register: (payload) =>
    request('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  login: (payload) =>
    request('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getMe: () => request('/api/auth/me'),

  getProtectedResources: () => request('/api/resources/protected'),

  // Admin endpoints
  getAdminOverview: () => request('/api/admin/overview'),
  getAdminSessions: () => request('/api/admin/sessions'),
  getAdminSessionDetail: (sessionId) => request(`/api/admin/sessions/${sessionId}`),
  overrideSession: (sessionId, action, reason) =>
    request(`/api/admin/sessions/${sessionId}/override`, {
      method: 'POST',
      body: JSON.stringify({ action, reason }),
    }),

  openAdminWebSocket: (onMessage, onStatusChange) => {
    const jwt = getAuthToken();
    if (!jwt) return null;
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${proto}//${window.location.host}/ws/admin?token=${encodeURIComponent(jwt)}`;
    const ws = new WebSocket(wsUrl);
    ws.onopen = () => onStatusChange?.('connected');
    ws.onclose = () => onStatusChange?.('disconnected');
    ws.onerror = () => onStatusChange?.('error');
    ws.onmessage = (evt) => {
      try {
        onMessage(JSON.parse(evt.data));
      } catch {
        // ignore malformed frames
      }
    };
    return ws;
  },
};
