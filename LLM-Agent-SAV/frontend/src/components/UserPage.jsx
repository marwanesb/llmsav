import React, { useState, useEffect, useCallback, useRef } from 'react';
import './UserPage.css';
import { getBackendTickets, getEmailSettings, updateBackendTicket } from '../api/client';
import { UrgencyBadge } from './StatusBadge';

// ── Helpers ───────────────────────────────────────────────────────────────────
function timeAgo(iso) {
  if (!iso) return '';
  const d = new Date(iso);
  const diff = Math.floor((Date.now() - d) / 1000);
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function AvatarIcon({ name }) {
  const initials = (name || 'U').split(' ').map(w => w[0]).join('').toUpperCase().slice(0, 2);
  const colors = ['#002F6C', '#2563eb', '#7c3aed', '#0891b2', '#059669', '#d97706'];
  const color = colors[(name?.charCodeAt(0) || 0) % colors.length];
  return <div className="up-avatar" style={{ background: color }}>{initials}</div>;
}

function UrgencyPill({ urgency }) {
  const map = {
    high: ['#fef2f2', '#dc2626'],
    medium: ['#fffbeb', '#d97706'],
    low: ['#f0fdf4', '#16a34a'],
  };
  const [bg, color] = map[urgency] || map.medium;
  return (
    <span className="up-urgency-pill" style={{ background: bg, color }}>
      {urgency}
    </span>
  );
}

// ═══════════════════════════════════════════════════════════════════════════════
export default function UserPage() {
  const [emails, setEmails] = useState([]);
  const [selected, setSelected] = useState(null);
  const [listeningEmail, setLE] = useState('support@votre-domaine.com');
  const [sending, setSending] = useState(false);
  const [sentIds, setSentIds] = useState(new Set());
  const [filter, setFilter] = useState('all');
  const prevRef = useRef(0);

  const loadEmails = useCallback(async () => {
    try {
      const data = await getBackendTickets();
      const sorted = data.sort((a, b) => new Date(b.submittedAt) - new Date(a.submittedAt));
      setEmails(sorted);
      prevRef.current = sorted.length;
    } catch (err) {
      console.error('Failed to load emails:', err);
    }
  }, []);

  useEffect(() => {
    getEmailSettings().then(s => { if (s?.email) setLE(s.email); }).catch(() => { });
    loadEmails();
    const id = setInterval(loadEmails, 4000);
    return () => clearInterval(id);
  }, [loadEmails]);

  useEffect(() => { }, [selected?.id]);

  const handleSendToAdmin = async () => {
    if (!selected) return;
    setSending(true);
    try {
      await updateBackendTicket(selected.id, { status: 'pending', forwarded: true });
      setSentIds(prev => new Set([...prev, selected.id]));
      setSelected(prev => ({ ...prev, status: 'pending', forwarded: true }));
      loadEmails();
    } catch (err) { console.error(err); }
    finally { setSending(false); }
  };

  const filtered = emails.filter(e => {
    if (filter === 'pending') return e.status === 'pending';
    if (filter === 'processed') return e.status === 'processed';
    return true;
  });

  const pendingCount = emails.filter(e => e.status === 'pending').length;

  return (
    <div className="user-page">

      {/* ── Hero ── */}
      <div className="user-hero">
        <div className="user-hero-inner">
          <div className="user-hero-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="1.5">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
              <circle cx="12" cy="7" r="4" />
            </svg>
          </div>
          <div className="user-hero-text">
            <h1 className="user-hero-title">Customer Support Portal</h1>
            <p className="user-hero-sub">
              Experiencing an issue with your vehicle? Tell us about it and our team will respond with a personalised solution.
            </p>
          </div>
          <div className="webhook-badge">
            <div className="webhook-dot-sm"></div>
            Webhook Active
          </div>
        </div>
        <div className="user-promise-bar">
          {[
            { icon: '⚡', text: 'Fast Response' },
            { icon: '🛡️', text: 'Warranty Coverage' },
            { icon: '🤖', text: 'AI-Powered Support' },
            { icon: '🌐', text: 'Multilingual' },
          ].map(item => (
            <div key={item.text} className="promise-item">
              <span className="promise-icon">{item.icon}</span>
              <span className="promise-text">{item.text}</span>
            </div>
          ))}
        </div>
      </div>

      {/* ── Live Inbox ── */}
      <div className="up-inbox-area">
        <div className="up-inbox-title">
          📬 Live Email Inbox
          <span className="up-inbox-hint">
            Listening: <strong>{listeningEmail}</strong>
          </span>
        </div>

        <div className="up-split">
          {/* Left — list */}
          <aside className="up-list-panel">
            <div className="up-tabs">
              {['all', 'pending', 'analysed', 'processed'].map(f => (
                <button
                  key={f}
                  className={`up-tab${filter === f ? ' up-tab--on' : ''}`}
                  onClick={() => setFilter(f)}
                >
                  {f.charAt(0).toUpperCase() + f.slice(1)}
                  {f === 'pending' && pendingCount > 0 && (
                    <span className="up-badge">{pendingCount}</span>
                  )}
                </button>
              ))}
            </div>

            <div className="up-list">
              {filtered.length === 0 ? (
                <div className="up-list-empty">
                  <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
                    <path d="M3 8l7.89 5.26a2 2 0 0 0 2.22 0L21 8M5 19h14a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2z" />
                  </svg>
                  <p>No emails yet</p>
                  <small>Waiting for incoming emails…</small>
                </div>
              ) : (
                filtered.map(e => (
                  <div
                    key={e.id}
                    className={`up-item${selected?.id === e.id ? ' up-item--sel' : ''}`}
                    onClick={() => setSelected(e)}
                  >
                    <AvatarIcon name={e.customerName} />
                    <div className="up-item-meta">
                      <div className="up-item-name">{e.customerName || 'Unknown'}</div>
                      <div className="up-item-subj">{e.subject || 'No Subject'}</div>
                      <div className="up-item-prev">{(e.customer_message || '').slice(0, 70)}…</div>
                    </div>
                    <div className="up-item-right">
                      <span className="up-item-time">{timeAgo(e.submittedAt)}</span>
                      <span className={`up-dot up-dot--${e.status}`}></span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </aside>

          {/* Right — detail */}
          <main className="up-detail-panel">
            {!selected ? (
              <div className="up-detail-empty">
                <svg width="56" height="56" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1">
                  <path d="M3 8l7.89 5.26a2 2 0 0 0 2.22 0L21 8M5 19h14a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2z" />
                </svg>
                <p>Select an email to view details</p>
              </div>
            ) : (
              <div className="up-detail-body">
                {/* Header */}
                <div className="up-dh">
                  <AvatarIcon name={selected.customerName} />
                  <div className="up-dh-info">
                    <div className="up-dh-name">{selected.customerName}</div>
                    <div className="up-dh-subj">{selected.subject || 'Customer Request'}</div>
                    <div className="up-dh-time">{new Date(selected.submittedAt).toLocaleString()}</div>
                  </div>
                  <UrgencyBadge status={selected.status} />
                </div>

                {/* Message */}
                <div className="up-msg">{selected.customer_message}</div>

                {/* Vehicle cards */}
                <div className="up-vgrid">
                  {[
                    { label: 'VIN', val: selected.vin },
                    { label: 'Model', val: selected.model },
                    { label: 'Mileage', val: selected.mileage ? `${selected.mileage} km` : null },
                    { label: 'Language', val: selected.language },
                  ].map(({ label, val }) => (
                    <div key={label} className="up-vcard">
                      <div className="up-vcard-label">{label}</div>
                      <div className="up-vcard-val">
                        {val || <span className="up-vcard-missing">Not detected</span>}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Agent 7 follow-up — removed from customer view */}

                {/* Actions */}
                <div className="up-actions">
                  <button
                    className={`up-btn up-btn--green${sentIds.has(selected.id) ? ' up-btn--done' : ''}${sending ? ' up-btn--busy' : ''}`}
                    onClick={handleSendToAdmin}
                    disabled={sending || sentIds.has(selected.id)}
                  >
                    {sending
                      ? <><span className="up-spin"></span>Sending…</>
                      : sentIds.has(selected.id)
                        ? <>✅ Sent to Admin</>
                        : <>
                          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" /></svg>
                          Send to Admin
                        </>
                    }
                  </button>
                </div>
              </div>
            )}
          </main>
        </div>
      </div>
    </div>
  );
}
