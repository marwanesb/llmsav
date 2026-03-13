import React, { useState, useEffect, useCallback } from 'react';
import './AdminPage.css';
import ResultPanel from './ResultPanel';
import { UrgencyBadge } from './StatusBadge';
import { getTickets, updateTicket, clearTickets } from '../store/tickets';
import { processTicket } from '../api/client';

function timeAgo(isoString) {
  const diff = Math.floor((Date.now() - new Date(isoString)) / 1000);
  if (diff < 60) return `${diff}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

const SEED_TICKETS = [
  {
    id: 'seed-1',
    customer_message: "Hello, my 2022 Peugeot 208 won't start since this morning. Battery seems fine as headlights work. No dashboard error codes. VIN: VF3CCHNZ1HE123456, mileage approx. 35,000 km. Please help.",
    vin: 'VF3CCHNZ1HE123456',
    model: 'Peugeot 208',
    mileage: 35000,
    customerName: 'Jean-Paul Moreau',
    submittedAt: new Date(Date.now() - 1000 * 60 * 12).toISOString(),
    status: 'pending',
    aiResult: null,
  },
  {
    id: 'seed-2',
    customer_message: "My 2021 Jeep Grand Cherokee (VIN 1C4RJFLG3MC500001) shows transmission error code P0730. It has 52,000 miles and is still under warranty. The vehicle is not driveable. Please prioritise.",
    vin: '1C4RJFLG3MC500001',
    model: 'Jeep Grand Cherokee',
    mileage: 52000,
    customerName: 'Sarah Williams',
    submittedAt: new Date(Date.now() - 1000 * 60 * 47).toISOString(),
    status: 'pending',
    aiResult: null,
  },
  {
    id: 'seed-3',
    customer_message: "Good morning, I have a 2019 Fiat 500 (VIN ZFA3120000J123456, 28,000 km). The air conditioning stopped working last week — the fan runs but only warm air comes out. Issue started after a service.",
    vin: 'ZFA3120000J123456',
    model: 'Fiat 500',
    mileage: 28000,
    customerName: 'Marco Rossi',
    submittedAt: new Date(Date.now() - 1000 * 60 * 60 * 3).toISOString(),
    status: 'pending',
    aiResult: null,
  },
];

export default function AdminPage() {
  const [tickets, setTickets] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [generatingId, setGeneratingId] = useState(null);
  const [filter, setFilter] = useState('all'); // 'all' | 'pending' | 'processed'

  const loadTickets = useCallback(() => {
    let stored = getTickets();
    // Merge seed tickets if store is empty or seed tickets not present
    const storedIds = new Set(stored.map(t => t.id));
    const seeds = SEED_TICKETS.filter(s => !storedIds.has(s.id));
    if (seeds.length > 0) {
      const merged = [...stored, ...seeds].sort((a, b) => new Date(b.submittedAt) - new Date(a.submittedAt));
      localStorage.setItem('stellantis_tickets', JSON.stringify(merged));
      setTickets(merged);
    } else {
      setTickets(stored);
    }
  }, []);

  useEffect(() => {
    loadTickets();
    // Poll for new user submissions
    const interval = setInterval(loadTickets, 3000);
    return () => clearInterval(interval);
  }, [loadTickets]);

  const selectedTicket = tickets.find(t => t.id === selectedId);

  const filteredTickets = tickets.filter(t => {
    if (filter === 'pending') return t.status === 'pending';
    if (filter === 'processed') return t.status === 'processed';
    return true;
  });

  async function handleGenerateResponse(ticket) {
    setGeneratingId(ticket.id);
    try {
      const payload = { customer_message: ticket.customer_message };
      if (ticket.vin) payload.vin = ticket.vin;
      if (ticket.model) payload.model = ticket.model;
      if (ticket.mileage) payload.mileage = ticket.mileage;
      if (ticket.language_override) payload.language_override = ticket.language_override;

      const result = await processTicket(payload);

      const updated = updateTicket(ticket.id, { status: 'processed', aiResult: result });
      setTickets(prev => prev.map(t => t.id === ticket.id ? { ...t, status: 'processed', aiResult: result } : t));
    } catch (err) {
      const errorMsg = err?.response?.data?.detail || err?.message || 'API error';
      updateTicket(ticket.id, { status: 'error', errorMsg });
      setTickets(prev => prev.map(t => t.id === ticket.id ? { ...t, status: 'error', errorMsg } : t));
    } finally {
      setGeneratingId(null);
    }
  }

  function handleClearAll() {
    if (window.confirm('Clear all tickets? This cannot be undone.')) {
      clearTickets();
      setTickets([]);
      setSelectedId(null);
    }
  }

  const pendingCount = tickets.filter(t => t.status === 'pending').length;

  return (
    <div className="admin-page">
      {/* Admin header strip */}
      <div className="admin-strip">
        <div className="admin-strip-inner">
          <div className="admin-strip-left">
            <div className="admin-badge">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
              </svg>
              Admin Panel
            </div>
            <h2 className="admin-strip-title">Email Inbox &amp; Response Generation</h2>
          </div>
          <div className="admin-strip-right">
            {pendingCount > 0 && (
              <span className="pending-count-badge">{pendingCount} pending</span>
            )}
            <button className="clear-btn" onClick={handleClearAll}>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polyline points="3,6 5,6 21,6"/><path d="M19,6v14a2,2,0,0,1-2,2H7a2,2,0,0,1-2-2V6m3,0V4a2,2,0,0,1,2-2h4a2,2,0,0,1,2,2v2"/>
              </svg>
              Clear All
            </button>
            <button className="refresh-btn" onClick={loadTickets}>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <polyline points="23,4 23,10 17,10"/><polyline points="1,20 1,14 7,14"/>
                <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
              </svg>
              Refresh
            </button>
          </div>
        </div>
      </div>

      <div className="admin-body">
        {/* Left: inbox list */}
        <div className="inbox-col">
          {/* Filter tabs */}
          <div className="inbox-filters">
            {['all', 'pending', 'processed'].map(f => (
              <button
                key={f}
                className={`filter-btn ${filter === f ? 'filter-btn--active' : ''}`}
                onClick={() => setFilter(f)}
              >
                {f.charAt(0).toUpperCase() + f.slice(1)}
                {f === 'pending' && pendingCount > 0 && (
                  <span className="filter-count">{pendingCount}</span>
                )}
              </button>
            ))}
          </div>

          {/* Inbox items */}
          <div className="inbox-list">
            {filteredTickets.length === 0 ? (
              <div className="inbox-empty">
                <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
                  <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
                  <polyline points="22,6 12,13 2,6"/>
                </svg>
                <p>No {filter !== 'all' ? filter : ''} tickets</p>
              </div>
            ) : filteredTickets.map(ticket => (
              <div
                key={ticket.id}
                id={`ticket-${ticket.id}`}
                className={`inbox-item ${selectedId === ticket.id ? 'inbox-item--selected' : ''} ${ticket.status === 'processed' ? 'inbox-item--done' : ''}`}
                onClick={() => setSelectedId(ticket.id)}
              >
                <div className="inbox-item-header">
                  <span className="inbox-sender">
                    <span className="sender-avatar">
                      {(ticket.customerName || 'A').charAt(0).toUpperCase()}
                    </span>
                    {ticket.customerName || 'Anonymous Customer'}
                  </span>
                  <span className="inbox-time">{timeAgo(ticket.submittedAt)}</span>
                </div>
                <p className="inbox-model">{ticket.model || 'Unknown Vehicle'} {ticket.vin ? `· ${ticket.vin.slice(0, 8)}…` : ''}</p>
                <p className="inbox-preview">{ticket.customer_message.slice(0, 100)}…</p>
                <div className="inbox-item-footer">
                  <span className={`status-tag status-tag--${ticket.status}`}>
                    {ticket.status === 'pending' ? '● Pending' : ticket.status === 'processed' ? '✓ Processed' : '⚠ Error'}
                  </span>
                  {ticket.status === 'pending' && generatingId !== ticket.id && (
                    <button
                      className="quick-generate-btn"
                      onClick={e => { e.stopPropagation(); setSelectedId(ticket.id); handleGenerateResponse(ticket); }}
                    >
                      Generate →
                    </button>
                  )}
                  {generatingId === ticket.id && (
                    <span className="generating-spin"><span className="mini-spinner"/></span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: detail panel */}
        <div className="detail-col">
          {!selectedTicket ? (
            <div className="detail-empty">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z"/>
                <polyline points="22,6 12,13 2,6"/>
              </svg>
              <p className="detail-empty-title">Select an email</p>
              <p className="detail-empty-sub">Click a ticket on the left to view the message and generate an AI response.</p>
            </div>
          ) : (
            <div className="detail-panel">
              {/* Email header */}
              <div className="email-header">
                <div className="email-from">
                  <div className="email-avatar">
                    {(selectedTicket.customerName || 'A').charAt(0).toUpperCase()}
                  </div>
                  <div>
                    <div className="email-from-name">{selectedTicket.customerName || 'Anonymous Customer'}</div>
                    <div className="email-from-time">Submitted {timeAgo(selectedTicket.submittedAt)}</div>
                  </div>
                </div>
                <div className="email-meta-tags">
                  {selectedTicket.model && <span className="meta-tag">{selectedTicket.model}</span>}
                  {selectedTicket.vin && <span className="meta-tag meta-tag--mono">{selectedTicket.vin}</span>}
                  {selectedTicket.mileage && <span className="meta-tag">{selectedTicket.mileage.toLocaleString()} km</span>}
                </div>
              </div>

              {/* Email body */}
              <div className="email-body">
                {selectedTicket.customer_message.split('\n').map((line, i) => (
                  <p key={i}>{line || <br />}</p>
                ))}
              </div>

              {/* Generate button or result */}
              {selectedTicket.status === 'pending' && (
                <div className="generate-action">
                  <button
                    id="generate-response-btn"
                    className={`generate-btn ${generatingId === selectedTicket.id ? 'generate-btn--loading' : ''}`}
                    onClick={() => handleGenerateResponse(selectedTicket)}
                    disabled={generatingId === selectedTicket.id}
                  >
                    {generatingId === selectedTicket.id ? (
                      <>
                        <span className="spinner" />
                        Generating AI response…
                      </>
                    ) : (
                      <>
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <circle cx="12" cy="12" r="3"/>
                          <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83"/>
                        </svg>
                        Generate AI Response
                      </>
                    )}
                  </button>
                  <p className="generate-hint">The AI will analyse this message, search the knowledge base, and draft a personalised reply.</p>
                </div>
              )}

              {selectedTicket.status === 'error' && (
                <div className="error-bar">
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#b91c1c" strokeWidth="2">
                    <circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>
                  </svg>
                  {selectedTicket.errorMsg || 'Generation failed. Is the backend running?'}
                  <button className="retry-btn" onClick={() => handleGenerateResponse(selectedTicket)}>Retry</button>
                </div>
              )}

              {selectedTicket.status === 'processed' && selectedTicket.aiResult && (
                <div className="ai-result-section">
                  <div className="ai-result-label">
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0d9488" strokeWidth="2">
                      <circle cx="12" cy="12" r="3"/>
                      <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83"/>
                    </svg>
                    AI Response Generated
                  </div>
                  <ResultPanel result={selectedTicket.aiResult} error={null} />
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
