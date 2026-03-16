import React from 'react';
import './StatusBadge.css';

const URGENCY_CONFIG = {
  high: { label: 'High Urgency', color: 'badge--red', dot: '#ef4444' },
  medium: { label: 'Medium Urgency', color: 'badge--amber', dot: '#f59e0b' },
  low: { label: 'Low Urgency', color: 'badge--green', dot: '#10b981' },
};

const MATCH_CONFIG = {
  strong_match: { label: 'Strong Match', color: 'badge--blue', dot: '#002F6C' },
  weak_match: { label: 'Weak Match', color: 'badge--amber', dot: '#f59e0b' },
  no_match: { label: 'No Match', color: 'badge--grey', dot: '#9ca3af' },
};

const MODE_CONFIG = {
  complete_response: { label: 'Complete Response', color: 'badge--green' },
  follow_up_request: { label: 'Follow-up Requested', color: 'badge--amber' },
  escalation: { label: 'Escalated', color: 'badge--red' },
};

export function UrgencyBadge({ urgency }) {
  const cfg = URGENCY_CONFIG[urgency] || URGENCY_CONFIG.medium;
  return (
    <span className={`badge ${cfg.color}`}>
      <span className="badge-dot" style={{ background: cfg.dot }} />
      {cfg.label}
    </span>
  );
}

export function MatchBadge({ status }) {
  const cfg = MATCH_CONFIG[status] || MATCH_CONFIG.no_match;
  return (
    <span className={`badge ${cfg.color}`}>
      <span className="badge-dot" style={{ background: cfg.dot }} />
      {cfg.label}
    </span>
  );
}

export function ModeBadge({ mode }) {
  const cfg = MODE_CONFIG[mode] || { label: mode, color: 'badge--grey' };
  return (
    <span className={`badge ${cfg.color}`}>
      {cfg.label}
    </span>
  );
}
