import React, { useState, useEffect, useCallback } from 'react';
import './UserPage.css';
import TicketForm from './TicketForm';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

function timeAgo(iso) {
  if (!iso) return 'now';
  const d = new Date(iso);
  const diff = Math.floor((Date.now() - d) / 1000);
  if (diff < 60) return 'just now';
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return d.toLocaleDateString();
}

function statusColor(s) {
  return { pending: '#d97706', analysed: '#2563eb', processed: '#16a34a' }[s] || '#6b7280';
}

// ── Email Detail Modal ────────────────────────────────────────────────────────
function EmailModal({ email, onClose, onSend }) {
  const [sending, setSending] = useState(false);
  const [sent, setSent] = useState(false);

  useEffect(() => {
    const onKey = (e) => { if (e.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [onClose]);

  const handleSend = async () => {
    setSending(true);
    try {
      // Always re-POST to webhook → creates a fresh ticket in Admin even if deleted before
      await fetch(`${API}/webhook/email`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sender: email.customerName,
          subject: email.subject,
          body: email.customer_message,
        }),
      });
      setSent(true);
      onSend(email.id);
    } catch (err) {
      console.error(err);
    } finally {
      setSending(false);
    }
  };

  const fields = [
    { label: 'VIN', val: email.vin },
    { label: 'Model', val: email.model },
    { label: 'Mileage', val: email.mileage ? `${email.mileage} km` : null },
    { label: 'Language', val: email.language },
    { label: 'Urgency', val: email.urgency },
    { label: 'Status', val: email.status },
  ];

  return (
    <div className="em-backdrop" onClick={onClose}>
      <div className="em-modal" onClick={e => e.stopPropagation()}>

        {/* Header */}
        <div className="em-header">
          <div className="em-header-left">
            <div className="em-avatar">{(email.customerName || 'U')[0].toUpperCase()}</div>
            <div>
              <div className="em-from">{email.customerName || 'Unknown Sender'}</div>
              <div className="em-subject">{email.subject || 'Support Request'}</div>
              <div className="em-time">{email.submittedAt ? new Date(email.submittedAt).toLocaleString() : ''}</div>
            </div>
          </div>
          <button className="em-close" onClick={onClose} aria-label="Close">✕</button>
        </div>

        {/* Message body */}
        <div className="em-section-label">📩 Message</div>
        <div className="em-body">{email.customer_message}</div>

        {/* Extracted fields grid */}
        <div className="em-section-label">🔍 Extracted Information</div>
        <div className="em-grid">
          {fields.map(({ label, val }) => (
            <div key={label} className="em-field">
              <div className="em-field-label">{label}</div>
              <div className="em-field-val">
                {val
                  ? <span style={{ color: '#111827', fontWeight: 600 }}>{val}</span>
                  : <span className="em-field-missing">Not detected</span>
                }
              </div>
            </div>
          ))}
        </div>

        {/* Action footer */}
        <div className="em-footer">
          <button className="em-btn em-btn--ghost" onClick={onClose}>
            Close
          </button>
          <button
            className={`em-btn em-btn--send${sent ? ' em-btn--done' : ''}`}
            onClick={handleSend}
            disabled={sending || sent}
          >
            {sending
              ? <><span className="em-spin" /> Sending…</>
              : sent
                ? <>✅ Sent to Admin</>
                : <>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                    <line x1="22" y1="2" x2="11" y2="13" />
                    <polygon points="22 2 15 22 11 13 2 9 22 2" />
                  </svg>
                  Push to Admin
                </>
            }
          </button>
        </div>

      </div>
    </div>
  );
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function UserPage() {
  return (
    <div className="user-page">
      <div className="user-hero">
        <div className="user-hero-inner">
          <div className="user-hero-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="1.5">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
              <circle cx="12" cy="7" r="4" />
            </svg>
          </div>
          <div>
            <h1 className="user-hero-title">Customer Support Portal</h1>
            <p className="user-hero-sub">
              Experiencing an issue with your vehicle? Tell us about it and our team will respond with a personalised solution.
            </p>
          </div>
        </div>
        <div className="user-promise-bar">
          {[
            { icon: '', text: 'Fast Response' },
            { icon: '', text: 'Warranty Coverage' },
            { icon: '', text: 'AI-Powered Support' },
            { icon: '', text: 'Multilingual' },
          ].map(item => (
            <div key={item.text} className="promise-item">
              <span className="promise-icon">{item.icon}</span>
              <span className="promise-text">{item.text}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="user-content">
        <div className="user-form-col">
          <TicketForm mode="user" loading={false} />
        </div>
        <div className="user-info-col">
          <InfoCard />
        </div>
      </div>
    </div>
  );
}

// ── 5 persistent example emails (never deleted from sidebar) ─────────────────
const EXAMPLE_EMAILS = [
  {
    id: 'ex-1',
    customerName: 'oussama.echouiyab11@gmail.com',
    subject: 'Peugeot 208 won\'t start',
    customer_message: 'Hello, my 2022 Peugeot 208 has not started this morning. The battery is fine. VIN: VF3CCHMZ6LT123456. Mileage is around 34,500 km. Please help.',
    vin: 'VF3CCHMZ6LT123456', model: 'Peugeot 208', mileage: '34500', language: 'en', status: 'pending', submittedAt: null,
  },
  {
    id: 'ex-2',
    customerName: 'marco.rossi@yahoo.it',
    subject: 'Problema freni – Maserati Levante',
    customer_message: 'Buongiorno, la mia Maserati Levante 2021 ha un problema con i freni. Il pedale scende quasi fino al pavimento. VIN: ZAM57XSA5M1305412. Percorrenza: 52.000 km.',
    vin: 'ZAM57XSA5M1305412', model: 'Maserati Levante', mileage: '52000', language: 'it', status: 'pending', submittedAt: null,
  },
  {
    id: 'ex-3',
    customerName: 'claire.dupont@orange.fr',
    subject: 'Voyant moteur allumé – Citroën C5 Aircross',
    customer_message: 'Bonjour, le voyant moteur de mon Citroën C5 Aircross 2020 s\'est allumé hier soir sans raison apparente. VIN: VF7ACWJZXML456789. Kilométrage : 68 200 km.',
    vin: 'VF7ACWJZXML456789', model: 'Citroën C5 Aircross', mileage: '68200', language: 'fr', status: 'pending', submittedAt: null,
  },
  {
    id: 'ex-4',
    customerName: 'james.miller@gmail.com',
    subject: 'Jeep Grand Cherokee – Transmission Problem',
    customer_message: 'Hi, I have a 2019 Jeep Grand Cherokee and I\'m experiencing jerking when shifting gears, especially between 2nd and 3rd. VIN: 1C4RJFAG4KC789012. Current mileage: 91,000 km.',
    vin: '1C4RJFAG4KC789012', model: 'Jeep Grand Cherokee', mileage: '91000', language: 'en', status: 'pending', submittedAt: null,
  },
  {
    id: 'ex-5',
    customerName: 'ahmed.benali@hotmail.com',
    subject: 'Fiat 500 – Air conditioning not working',
    customer_message: 'Salam, my Fiat 500 2023 air conditioning stopped working last week. The fan blows but no cold air comes out. VIN: ZFABF1JA8P4098765. Around 12,000 km on the odometer.',
    vin: 'ZFABF1JA8P4098765', model: 'Fiat 500', mileage: '12000', language: 'ar', status: 'pending', submittedAt: null,
  },
];


// ── Sidebar Info Card ─────────────────────────────────────────────────────────
function InfoCard() {
  // sentIds persisted so "Sent" state survives page reload
  const [sentIds, setSentIds] = useState(() => {
    try { return new Set(JSON.parse(localStorage.getItem('sentExampleIds') || '[]')); }
    catch { return new Set(); }
  });
  const [open, setOpen] = useState(null);

  // Example emails are always shown; they never disappear
  const emails = EXAMPLE_EMAILS;

  const handleSent = (id) => {
    const next = new Set([...sentIds, id]);
    setSentIds(next);
    localStorage.setItem('sentExampleIds', JSON.stringify([...next]));
  };

  return (
    <div className="info-sidebar">

      {/* Live inbox mini-feed */}
      <div className="info-block info-block--inbox">
        <div className="inbox-mini-header">
          <h3 className="info-block-title" style={{ margin: 0 }}>📬 Live Inbox</h3>
          <span className="inbox-live-dot" />
        </div>

        {emails.length === 0 ? (
          <p className="inbox-mini-empty">No emails received yet…</p>
        ) : (
          <ul className="inbox-mini-list">
            {emails.map(e => (
              <li
                key={e.id}
                className={`inbox-mini-item${sentIds.has(e.id) ? ' inbox-mini-item--sent' : ''}`}
                onClick={() => setOpen(e)}
                title="Click to view details"
              >
                <div className="inbox-mini-meta">
                  <span className="inbox-mini-from">{e.customerName || 'Unknown'}</span>
                  <span className="inbox-mini-time">{timeAgo(e.submittedAt)}</span>
                </div>
                <div className="inbox-mini-subj">{e.subject || e.customer_message?.slice(0, 45) || '—'}</div>
                <div className="inbox-mini-row">
                  <span
                    className="inbox-mini-status"
                    style={{ background: `${statusColor(e.status)}18`, color: statusColor(e.status) }}
                  >
                    {sentIds.has(e.id) ? '✅ sent' : e.status}
                  </span>
                  <span className="inbox-mini-cta">View →</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
      {/* What to include */}
      <div className="info-block">
        <h3 className="info-block-title">What to include</h3>
        <ul className="info-list">
          {[
            'Your VIN (17-character code on dashboard/door frame)',
            'Vehicle model, year, and approximate mileage',
            'A clear description of the problem',
            'When the issue first appeared',
            'Any error codes displayed on the instrument panel',
          ].map(item => (
            <li key={item} className="info-list-item">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="2.5" style={{ flexShrink: 0, marginTop: 2 }}>
                <polyline points="20,6 9,17 4,12" />
              </svg>
              {item}
            </li>
          ))}
        </ul>
      </div>


      {/* Emergency */}
      <div className="info-block info-block--green">
        <div className="emergency-header">
          <span className="emergency-dot" />
          <h3 className="info-block-title" style={{ color: '#166534' }}>Emergency?</h3>
        </div>
        <p className="emergency-text">
          If your vehicle is immobilised on the road, contact our 24/7 breakdown assistance hotline immediately for priority support.
        </p>
        <div className="emergency-number">🆘 0800 123 456</div>
      </div>

      {/* Modal */}
      {open && (
        <EmailModal
          email={open}
          onClose={() => setOpen(null)}
          onSend={handleSent}
        />
      )}
    </div>
  );
}
