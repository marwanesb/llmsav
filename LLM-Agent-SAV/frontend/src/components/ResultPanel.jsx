import React, { useState } from 'react';
import './ResultPanel.css';
import KPICards from './KPICards';
import { UrgencyBadge, MatchBadge, ModeBadge } from './StatusBadge';

export default function ResultPanel({ result, error }) {
  const [copied, setCopied] = useState(false);

  if (error) {
    return (
      <div className="result-error-card">
        <div className="error-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#b91c1c" strokeWidth="2">
            <circle cx="12" cy="12" r="10"/>
            <line x1="12" y1="8" x2="12" y2="12"/>
            <line x1="12" y1="16" x2="12.01" y2="16"/>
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

  const { normalized_context, match_result, response_draft } = result;

  async function copyResponse() {
    try {
      await navigator.clipboard.writeText(response_draft?.response_text || '');
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {}
  }

  const topMatches = match_result?.top_matches || [];

  return (
    <div className="result-panel">
      {/* KPI summary row */}
      <KPICards result={result} />

      {/* AI Response Draft */}
      <div className="result-card">
        <div className="result-card-header">
          <div className="result-card-title-row">
            <div className="card-icon card-icon--teal">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#0d9488" strokeWidth="2">
                <circle cx="12" cy="12" r="3"/>
                <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83"/>
              </svg>
            </div>
            <div>
              <h3 className="result-card-title">AI Response Draft</h3>
              <div className="title-badges">
                <ModeBadge mode={response_draft?.mode} />
              </div>
            </div>
          </div>
          <button id="copy-response-btn" className="copy-btn" onClick={copyResponse}>
            {copied ? (
              <>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                  <polyline points="20,6 9,17 4,12"/>
                </svg>
                Copied!
              </>
            ) : (
              <>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <rect x="9" y="9" width="13" height="13" rx="2" ry="2"/>
                  <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>
                </svg>
                Copy
              </>
            )}
          </button>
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

      {/* Context extraction */}
      <div className="result-card">
        <div className="result-card-header" style={{ borderBottom: '1px solid #f3f4f6', paddingBottom: '14px', marginBottom: '16px' }}>
          <div className="result-card-title-row">
            <div className="card-icon card-icon--blue">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="2">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14,2 14,8 20,8"/>
              </svg>
            </div>
            <h3 className="result-card-title">Extracted Context</h3>
          </div>
          <div className="title-badges">
            <UrgencyBadge urgency={normalized_context?.urgency} />
            <MatchBadge status={match_result?.match_status} />
          </div>
        </div>

        <div className="context-grid">
          <div className="context-item">
            <span className="context-key">Issue Summary</span>
            <span className="context-val">{normalized_context?.issue_summary || '—'}</span>
          </div>
          <div className="context-item">
            <span className="context-key">Match Reasoning</span>
            <span className="context-val">{match_result?.reasoning || '—'}</span>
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

      {/* Retrieved knowledge */}
      {topMatches.length > 0 && (
        <div className="result-card">
          <div className="result-card-header" style={{ borderBottom: '1px solid #f3f4f6', paddingBottom: '14px', marginBottom: '16px' }}>
            <div className="result-card-title-row">
              <div className="card-icon card-icon--purple">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#7c3aed" strokeWidth="2">
                  <circle cx="11" cy="11" r="8"/>
                  <line x1="21" y1="21" x2="16.65" y2="16.65"/>
                </svg>
              </div>
              <h3 className="result-card-title">Retrieved Knowledge ({topMatches.length})</h3>
            </div>
          </div>
          <div className="matches-list">
            {topMatches.map((m, i) => (
              <div key={i} className="match-item">
                <div className="match-header">
                  <span className="match-source">{m.source_id || `Source ${i+1}`}</span>
                  <span className="match-score">{Math.round((m.score || 0) * 100)}% similarity</span>
                </div>
                <p className="match-content">{m.content}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
