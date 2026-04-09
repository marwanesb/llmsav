import React, { useState, useEffect } from 'react';
import './ResultPanel.css';
import KPICards from './KPICards';
import { UrgencyBadge, MatchBadge, ModeBadge } from './StatusBadge';

// ── Helpers ───────────────────────────────────────────────────────────────────

function scoreTier(score) {
  if (score >= 0.72) return 'strong';
  if (score >= 0.45) return 'weak';
  return 'none';
}

function scoreLabel(score) {
  const pct = Math.round(score * 100);
  const tier = scoreTier(score);
  if (tier === 'strong') return { pct, label: 'Strong', color: '#10b981' };
  if (tier === 'weak') return { pct, label: 'Weak', color: '#f59e0b' };
  return { pct, label: 'Low', color: '#ef4444' };
}

// ── ScoreChip ─────────────────────────────────────────────────────────────────
function ScoreChip({ score }) {
  const { pct, label, color } = scoreLabel(score);
  return (
    <span className="score-chip" style={{ background: `${color}18`, color, borderColor: `${color}55` }}>
      <span className="score-chip-bar" style={{ width: `${pct}%`, background: color }} />
      <span className="score-chip-text">{pct}% — {label}</span>
    </span>
  );
}

// ── ScoreRing (donut) ─────────────────────────────────────────────────────────
function ScoreRing({ score }) {
  const { pct, color } = scoreLabel(score);
  const r = 20;
  const circ = 2 * Math.PI * r;
  const dash = (pct / 100) * circ;

  return (
    <div className="score-ring-wrap" title={`${pct}% confidence`}>
      <svg width="52" height="52" viewBox="0 0 52 52">
        <circle cx="26" cy="26" r={r} fill="none" stroke="#e5e7eb" strokeWidth="5" />
        <circle
          cx="26" cy="26" r={r} fill="none"
          stroke={color} strokeWidth="5"
          strokeDasharray={`${dash} ${circ}`}
          strokeLinecap="round"
          transform="rotate(-90 26 26)"
          style={{ transition: 'stroke-dasharray 0.6s ease' }}
        />
      </svg>
      <span className="score-ring-pct" style={{ color }}>{pct}%</span>
    </div>
  );
}

// ── MatchCard (individual retrieval result) ───────────────────────────────────
function MatchCard({ match, index }) {
  const [expanded, setExpanded] = useState(false);
  const { pct, color } = scoreLabel(match.score);

  return (
    <div className="match-card" style={{ borderLeftColor: color }}>
      <div className="match-card-header">
        <div className="match-card-left">
          <span className="match-rank">#{index + 1}</span>
          <span className="match-source-name">{match.source_id || `Source ${index + 1}`}</span>
        </div>
        <ScoreChip score={match.score} />
      </div>

      {/* Score mini-bar */}
      <div className="match-bar-track">
        <div className="match-bar-fill" style={{ width: `${pct}%`, background: color }} />
      </div>

      <p className={`match-excerpt ${expanded ? 'match-excerpt--full' : ''}`}>
        {match.content}
      </p>

      {match.content && match.content.length > 160 && (
        <button className="match-expand-btn" onClick={() => setExpanded(e => !e)}>
          {expanded ? '▲ Show less' : '▼ See full text'}
        </button>
      )}

      {/* Metadata tags */}
      {match.metadata && Object.keys(match.metadata).length > 0 && (
        <div className="match-meta-row">
          {Object.entries(match.metadata)
            .filter(([k, v]) => v && k !== 'source_id')
            .slice(0, 4)
            .map(([k, v]) => (
              <span key={k} className="match-meta-tag">
                <span className="match-meta-key">{k}</span>
                <span className="match-meta-val">{String(v)}</span>
              </span>
            ))}
        </div>
      )}
    </div>
  );
}

// ── MatchingPanel ─────────────────────────────────────────────────────────────
function MatchingPanel({ match_result }) {
  const topMatches = match_result?.top_matches || [];
  const score = match_result?.confidence_score || 0;
  const status = match_result?.match_status || 'no_match';

  if (topMatches.length === 0 && status === 'no_match') {
    return (
      <div className="result-card match-empty-card">
        <div className="result-card-header" style={{ borderBottom: '1px solid #f3f4f6', paddingBottom: 14, marginBottom: 16 }}>
          <div className="result-card-title-row">
            <div className="card-icon card-icon--purple">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" strokeWidth="2">
                <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
              </svg>
            </div>
            <h3 className="result-card-title">Similarity Matching</h3>
          </div>
          <MatchBadge status={status} />
        </div>
        <div className="match-no-results">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
            <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
          </svg>
          <p>No similar cases found in the knowledge base.</p>
          <small>Ingest historical tickets to enable similarity matching.</small>
        </div>
      </div>
    );
  }

  const { color } = scoreLabel(score);

  return (
    <div className="result-card">
      <div className="result-card-header" style={{ borderBottom: '1px solid #f3f4f6', paddingBottom: 14, marginBottom: 16 }}>
        <div className="result-card-title-row">
          <div className="card-icon card-icon--purple">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" strokeWidth="2">
              <circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
          </div>
          <div>
            <h3 className="result-card-title">Similarity Matching <span className="match-count-badge">{topMatches.length} result{topMatches.length !== 1 ? 's' : ''}</span></h3>
          </div>
        </div>
        <MatchBadge status={status} />
      </div>

      {/* Overview row: ring + reasoning */}
      <div className="match-overview">
        <ScoreRing score={score} />
        <div className="match-overview-text">
          <p className="match-reasoning">{match_result?.reasoning || '—'}</p>
          {/* Global confidence bar */}
          <div className="match-global-bar-track">
            <div
              className="match-global-bar-fill"
              style={{ width: `${Math.round(score * 100)}%`, background: color }}
            />
            <div className="match-global-bar-markers">
              <span style={{ left: '45%' }} className="match-bar-marker" title="Weak threshold (45%)" />
              <span style={{ left: '72%' }} className="match-bar-marker match-bar-marker--strong" title="Strong threshold (72%)" />
            </div>
          </div>
          <div className="match-threshold-legend">
            <span><span className="legend-dot" style={{ background: '#ef4444' }} />No match (&lt;45%)</span>
            <span><span className="legend-dot" style={{ background: '#f59e0b' }} />Weak (45-71%)</span>
            <span><span className="legend-dot" style={{ background: '#10b981' }} />Strong (≥72%)</span>
          </div>
        </div>
      </div>

      {/* Per-match cards */}
      <div className="match-cards-list">
        {topMatches.map((m, i) => (
          <MatchCard key={i} match={m} index={i} />
        ))}
      </div>
    </div>
  );
}

// ── RelancePanel (Agent 7 specialized follow-up) ─────────────────────────────
function RelancePanel({ agent7_result }) {
  if (!agent7_result) return null;

  const { email_relance, champs_manquants_libelles, relance_id } = agent7_result;

  return (
    <div className="result-card relance-card" style={{ borderLeft: '4px solid #f97316' }}>
      <div className="result-card-header">
        <div className="result-card-title-row">
          <div className="card-icon" style={{ backgroundColor: '#fff7ed' }}>
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#f97316" strokeWidth="2">
              <path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z" /><line x1="12" y1="9" x2="12" y2="13" /><line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>
          </div>
          <div>
            <h3 className="result-card-title">Agent 7 Relance — Missing Information</h3>
            <div className="title-badges">
              <span className="status-badge status-badge--warning">Follow-up Required</span>
            </div>
          </div>
        </div>
        <span className="match-meta-tag"><span className="match-meta-key">ID</span><span className="match-meta-val">{relance_id}</span></span>
      </div>

      <div className="relance-alert-box">
        <p className="relance-alert-title">The following critical information is missing:</p>
        <div className="relance-missing-tags">
          {champs_manquants_libelles.map(lbl => (
            <span key={lbl} className="missing-field-tag">{lbl}</span>
          ))}
        </div>
      </div>

      <div className="relance-email-preview">
        <p className="relance-email-label">Suggested Follow-up Email (Auto-generated by Agent 7):</p>
        <div className="relance-email-content">
          <p className="relance-email-subject"><strong>Subject:</strong> {email_relance.objet}</p>
          <div className="relance-email-body">
            {email_relance.corps.split('\n').map((line, i) => (
              <p key={i}>{line || <br />}</p>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

// ── Main ResultPanel ──────────────────────────────────────────────────────────

export default function ResultPanel({ result, error, onRegenerate, onSendEmail, isSending, isSent }) {
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setCopied(false);
  }, [result]);

  if (error) {
    return (
      <div className="result-error-card">
        <div className="error-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#b91c1c" strokeWidth="2">
            <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
        </div>
        <div>
          <h3 className="error-title">Processing Failed</h3>
          <p className="error-msg">{error}</p>
        </div>
      </div>
    );
  }

  if (!result) return null;

  const { normalized_context, match_result, response_draft, agent7_result } = result;

  async function copyResponse() {
    try {
      await navigator.clipboard.writeText(response_draft?.response_text || '');
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch { }
  }

  return (
    <div className="result-panel">
      {/* KPI summary row */}
      <KPICards result={result} />

      {/* Relance Agent 7 (if applicable) */}
      <RelancePanel agent7_result={agent7_result} />

      {/* AI Response Draft */}
      <div className="result-card">
        <div className="result-card-header">
          <div className="result-card-title-row">
            <div className="card-icon card-icon--teal">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#0d9488" strokeWidth="2">
                <circle cx="12" cy="12" r="3" />
                <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
              </svg>
            </div>
            <div>
              <h3 className="result-card-title">AI Response Draft</h3>
              <div className="title-badges">
                <ModeBadge mode={response_draft?.mode} />
              </div>
            </div>
          </div>
          <div className="header-actions">
            {onRegenerate && (
              <button id="regenerate-response-btn" className="regenerate-btn" onClick={onRegenerate} disabled={isSending}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <path d="M21 2v6h-6M3 12a9 9 0 0115-6.7L21 8M3 22v-6h6M21 12a9 9 0 01-15 6.7L3 16" />
                </svg>
                Regenerate
              </button>
            )}
            {onSendEmail && (
              <button 
                id="send-response-btn" 
                className={`send-btn ${isSent ? 'sent' : ''}`} 
                onClick={() => onSendEmail(response_draft?.response_text)} 
                disabled={isSending}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: '115px', justifyContent: 'center' }}>
                  {isSending ? (
                    <>
                      <div className="modern-spinner">
                        <div className="spinner-inner"></div>
                      </div>
                      <span>Sending...</span>
                    </>
                  ) : isSent ? (
                    <>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                        <path d="M21 2v6h-6M3 12a9 9 0 0115-6.7L21 8" />
                      </svg>
                      <span>Resend</span>
                    </>
                  ) : (
                    <>
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                        <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
                      </svg>
                      <span>Send to Customer</span>
                    </>
                  )}
                </div>
              </button>
            )}
            <button id="copy-response-btn" className="copy-btn" onClick={copyResponse}>
              {copied ? (
                <>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><polyline points="20,6 9,17 4,12" /></svg>
                  Copied!
                </>
              ) : (
                <>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2" /><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" /></svg>
                  Copy
                </>
              )}
            </button>
          </div>
        </div>
        <div className="response-text">
          {response_draft?.response_text?.split('\n').map((line, i) => (
            <p key={i}>{line || <br />}</p>
          ))}
        </div>
        {response_draft?.evidence_summary && (
          <div className="evidence-box">
            <p className="evidence-label">Evidence Used</p>
            <p className="evidence-text">{response_draft.evidence_summary}</p>
          </div>
        )}
      </div>

      {/* Extracted Context */}
      <div className="result-card">
        <div className="result-card-header" style={{ borderBottom: '1px solid #f3f4f6', paddingBottom: '14px', marginBottom: '16px' }}>
          <div className="result-card-title-row">
            <div className="card-icon card-icon--blue">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                <polyline points="14,2 14,8 20,8" />
              </svg>
            </div>
            <h3 className="result-card-title">Extracted Context</h3>
          </div>
          <div className="title-badges">
            <UrgencyBadge urgency={normalized_context?.urgency} />
          </div>
        </div>
        <div className="context-grid">
          <div className="context-item">
            <span className="context-key">Issue Summary</span>
            <span className="context-val">{normalized_context?.issue_summary || '—'}</span>
          </div>
          {normalized_context?.key_entities && Object.entries(normalized_context.key_entities).map(([k, v]) =>
            v ? (
              <div key={k} className="context-item">
                <span className="context-key">{k.charAt(0).toUpperCase() + k.slice(1)}</span>
                <span className="context-val context-val--mono">{String(v)}</span>
              </div>
            ) : null
          )}
        </div>
      </div>

      {/* Similarity Matching Panel */}
      <MatchingPanel match_result={match_result} />
    </div>
  );
}
