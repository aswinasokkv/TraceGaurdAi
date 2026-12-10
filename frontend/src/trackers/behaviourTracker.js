/**
 * Privacy-Preserving Real-Time Behavioural Tracker (`frontend/src/trackers/behaviourTracker.js`)
 *
 * Collects interaction telemetry in the background:
 *  - Mouse: cursor coordinates, timestamps, clicks, scroll wheel
 *  - Keyboard: keydown/keyup TIMING ONLY (hold duration & inter-key interval).
 *              NEVER records key characters, key codes, passwords, or form text!
 *  - Browser: scroll speed/delta, route navigations, form focus timing
 *
 * If a session was BLOCKED, refreshing the browser page starts a fresh clean session,
 * while staying on the site without refreshing keeps the entire page locked.
 */

import {
  api,
  clearSessionCredentials,
  getSessionCredentials,
  setSessionCredentials,
} from '../services/api';

export const BLOCK_COOLDOWN_MS = 30000;

export function getBlockCooldown() {
  try {
    const until = Number(localStorage.getItem('tg_block_until') || 0);
    if (until && Date.now() < until) {
      const info = JSON.parse(localStorage.getItem('tg_block_info') || '{}');
      return { active: true, until, remainingMs: until - Date.now(), info };
    }
    localStorage.removeItem('tg_block_until');
    localStorage.removeItem('tg_block_info');
  } catch {
    // ignore storage errors
  }
  return { active: false, until: 0, remainingMs: 0, info: {} };
}

export function setBlockCooldown(info = {}) {
  try {
    const existing = Number(localStorage.getItem('tg_block_until') || 0);
    const until = existing && Date.now() < existing ? existing : Date.now() + BLOCK_COOLDOWN_MS;
    localStorage.setItem('tg_block_until', String(until));
    localStorage.setItem(
      'tg_block_info',
      JSON.stringify({
        sessionId: info.sessionId || null,
        reason: info.reason || null,
        trustScore: info.trustScore ?? null,
      })
    );
    return until;
  } catch {
    return Date.now() + BLOCK_COOLDOWN_MS;
  }
}

export function clearBlockCooldown() {
  try {
    localStorage.removeItem('tg_block_until');
    localStorage.removeItem('tg_block_info');
  } catch {
    // ignore
  }
}

class BehaviourTracker {
  constructor() {
    this.buffer = [];
    this.started = false;
    this.startTime = performance.now();
    this.lastMoveTs = 0;
    this.lastScrollTs = 0;
    this.lastKeyDownTs = null;
    this.activeKeys = new Map();
    this.flushTimer = null;
    this.paused = false;
    this.listeners = new Set();
    this.predictionSeq = 0;
    this.lastStatus = {
      session_id: null,
      status: 'ACTIVE',
      trust_score: 85.0,
      risk_category: 'TRUSTED_HUMAN',
      prediction_seq: 0,
    };
  }

  subscribe(fn) {
    this.listeners.add(fn);
    fn(this.lastStatus);
    return () => this.listeners.delete(fn);
  }

  notify(statusObj) {
    let next = { ...this.lastStatus, ...statusObj };
    if (next.status === 'BLOCKED') {
      const until = setBlockCooldown({
        sessionId: next.session_id,
        reason: next.detection_reason,
        trustScore: next.trust_score,
      });
      next.block_until = until;
    }
    this.lastStatus = next;
    for (const fn of this.listeners) {
      fn(this.lastStatus);
    }
  }

  nowMs() {
    return Math.round((performance.now() - this.startTime) * 10) / 10;
  }

  async startFreshSession() {
    clearSessionCredentials();
    this.buffer = [];
    this.startTime = performance.now();
    const res = await api.startSession(true);
    setSessionCredentials(res.session_id, res.session_token);
    this.notify({
      session_id: res.session_id,
      status: res.status,
      trust_score: res.trust_score,
      risk_category: res.risk_category,
      detection_reason: '',
      security_action: null,
      modalities_observed: null,
      human_probability: undefined,
      bot_probability: undefined,
      is_simulated_bot: false,
    });
    return res;
  }

  async init() {
    if (this.started) return;
    this.started = true;

    const cooldown = getBlockCooldown();
    if (cooldown.active) {
      this.notify({
        session_id: cooldown.info?.sessionId || null,
        status: 'BLOCKED',
        trust_score: cooldown.info?.trustScore ?? 0,
        risk_category: 'HIGH_RISK',
        security_action: 'BLOCK',
        detection_reason: cooldown.info?.reason || 'Security cooldown active after bot detection',
        block_until: cooldown.until,
      });
      return;
    }

    const { sessionId, sessionToken } = getSessionCredentials();
    if (!sessionId || !sessionToken) {
      try {
        await this.startFreshSession();
      } catch (err) {
        console.error('Failed to start TRACEGUARD session:', err);
      }
    } else {
      try {
        const status = await api.getSessionStatus();
        if (status.status === 'BLOCKED') {
          const until = setBlockCooldown({
            sessionId: status.session_id,
            reason: status.latest_reason,
            trustScore: status.trust_score,
          });
          this.notify({
            ...status,
            detection_reason: status.latest_reason,
            block_until: until,
          });
          return;
        } else {
          this.notify(status);
        }
      } catch {
        try {
          await this.startFreshSession();
        } catch (err) {
          console.error('Failed to recover TRACEGUARD session:', err);
        }
      }
    }

    this._attachListeners();
    this.flushTimer = window.setInterval(() => this.flush(), 3500);
  }

  _attachListeners() {
    this._onMouseMove = (e) => {
      const now = performance.now();
      if (now - this.lastMoveTs < 15) return;
      this.lastMoveTs = now;
      this.pushEvent({
        modality: 'mouse',
        event_type: 'mousemove',
        timestamp: this.nowMs(),
        x_position: Math.round(e.clientX),
        y_position: Math.round(e.clientY),
      });
    };

    this._onMouseDown = (e) => {
      this.pushEvent({
        modality: 'mouse',
        event_type: 'mousedown',
        timestamp: this.nowMs(),
        x_position: Math.round(e.clientX),
        y_position: Math.round(e.clientY),
      });
    };

    this._onClick = (e) => {
      const ts = this.nowMs();
      const tag = e.target?.tagName?.toLowerCase() || 'element';
      this.pushEvent({
        modality: 'mouse',
        event_type: 'click',
        timestamp: ts,
        x_position: Math.round(e.clientX),
        y_position: Math.round(e.clientY),
      });
      if (tag !== 'input' && tag !== 'textarea' && tag !== 'select') {
        this.pushEvent({
          modality: 'browser',
          event_type: 'button_click',
          timestamp: ts,
          element_type: tag,
        });
      }
    };

    this._onKeyDown = (e) => {
      if (e.repeat) return;
      const ts = this.nowMs();
      const iki = this.lastKeyDownTs !== null ? Math.max(0, ts - this.lastKeyDownTs) : null;
      this.lastKeyDownTs = ts;
      this.activeKeys.set(e.code || 'key', ts);

      this.pushEvent({
        modality: 'keyboard',
        event_type: 'keydown',
        timestamp: ts,
        key_interval: iki !== null ? Math.round(iki * 10) / 10 : null,
      });
    };

    this._onKeyUp = (e) => {
      const ts = this.nowMs();
      const keyToken = e.code || 'key';
      const downTs = this.activeKeys.get(keyToken);
      this.activeKeys.delete(keyToken);
      const hold = downTs !== undefined ? Math.max(5, ts - downTs) : null;

      this.pushEvent({
        modality: 'keyboard',
        event_type: 'keyup',
        timestamp: ts,
        key_hold_duration: hold !== null ? Math.round(hold * 10) / 10 : null,
      });
    };

    this._onScroll = () => {
      const now = performance.now();
      if (now - this.lastScrollTs < 120) return;
      const dtSec = Math.max((now - this.lastScrollTs) / 1000, 0.05);
      this.lastScrollTs = now;
      const delta = window.scrollY;
      this.pushEvent({
        modality: 'browser',
        event_type: 'scroll',
        timestamp: this.nowMs(),
        scroll_delta_y: Math.round(delta),
        scroll_speed: Math.round((Math.abs(delta) / dtSec) * 10) / 10,
      });
    };

    this._onFocusIn = (e) => {
      const tag = e.target?.tagName?.toLowerCase();
      if (tag === 'input' || tag === 'textarea' || tag === 'select') {
        this.pushEvent({
          modality: 'browser',
          event_type: 'form_interaction',
          timestamp: this.nowMs(),
          element_type: tag,
        });
      }
    };

    window.addEventListener('mousemove', this._onMouseMove, { passive: true });
    window.addEventListener('mousedown', this._onMouseDown, { passive: true });
    window.addEventListener('click', this._onClick, { passive: true });
    window.addEventListener('keydown', this._onKeyDown, { passive: true });
    window.addEventListener('keyup', this._onKeyUp, { passive: true });
    window.addEventListener('scroll', this._onScroll, { passive: true });
    window.addEventListener('focusin', this._onFocusIn, { passive: true });
  }

  recordNavigation(routePath) {
    if (!this.started) return;
    this.pushEvent({
      modality: 'browser',
      event_type: 'navigation',
      timestamp: this.nowMs(),
      element_type: routePath.slice(0, 40),
    });
  }

  setPaused(flag) {
    this.paused = Boolean(flag);
    if (this.paused) {
      this.buffer = [];
    }
  }

  pushEvent(ev) {
    if (this.paused || this.lastStatus?.status === 'BLOCKED') return;
    this.buffer.push(ev);
    if (this.buffer.length >= 65) {
      this.flush();
    }
  }

  async flush() {
    if (this.paused || this.buffer.length === 0 || this.lastStatus?.status === 'BLOCKED') return;
    const { sessionId, sessionToken } = getSessionCredentials();
    if (!sessionId || !sessionToken) return;

    const batch = this.buffer.splice(0, 120);
    try {
      const res = await api.sendBehaviourEvents(batch, batch.length >= 8);
      if (res.prediction) {
        this.predictionSeq += 1;
        this.notify({
          session_id: res.session_id,
          status: res.session_status,
          prediction_seq: this.predictionSeq,
          ...res.prediction,
        });
      } else {
        this.notify({ status: res.session_status });
      }
    } catch (err) {
      if (err.status === 403) {
        this.predictionSeq += 1;
        this.notify({
          status: 'BLOCKED',
          risk_category: 'HIGH_RISK',
          security_action: 'BLOCK',
          prediction_seq: this.predictionSeq,
        });
      }
    }
  }

  destroy() {
    if (this.flushTimer) window.clearInterval(this.flushTimer);
    window.removeEventListener('mousemove', this._onMouseMove);
    window.removeEventListener('mousedown', this._onMouseDown);
    window.removeEventListener('click', this._onClick);
    window.removeEventListener('keydown', this._onKeyDown);
    window.removeEventListener('keyup', this._onKeyUp);
    window.removeEventListener('scroll', this._onScroll);
    window.removeEventListener('focusin', this._onFocusIn);
    this.started = false;
  }
}

export const behaviourTracker = new BehaviourTracker();
