import React from 'react';
import './KPICards.css';

export default function KPICards({ result }) {
  const { detected_language, normalized_context, match_result, status_path_taken } = result;
  const confidence = Math.round((match_result?.confidence_score || 0) * 100);
  const matchStatus = match_result?.match_status || 'no_match';

  const LANG_NAMES = {
    fr: 'French 🇫🇷', en: 'English 🇬🇧', es: 'Spanish 🇪🇸',
    de: 'German 🇩🇪', it: 'Italian 🇮🇹', ar: 'Arabic 🇲🇦',
  };

  // Bar colour from score — three tier gradient
  function barColor(score) {
    if (score >= 72) return '#10b981'; // strong
    if (score >= 45) return '#f59e0b'; // weak
    return '#ef4444';                   // none
  }

  function tierLabel(score, status) {
    if (status === 'strong_match') return 'Strong Match';
    if (status === 'weak_match')   return 'Weak Match';
    if (score === 0)               return 'No KB data';
    return 'No Match';
  }

  const cards = [
    {
      id: 'kpi-language',
      icon: '🌐',
      label: 'Detected Language',
      value: LANG_NAMES[detected_language] || detected_language?.toUpperCase() || '—',
      sub: 'Auto-detected from message',
    },
    {
      id: 'kpi-confidence',
      label: 'Confidence Score',
      value: `${confidence}%`,
      sub: tierLabel(confidence, matchStatus),
      isConfidence: true,
      score: confidence,
    },
    {
      id: 'kpi-urgency',
      label: 'Urgency Level',
      value: normalized_context?.urgency
        ? normalized_context.urgency.charAt(0).toUpperCase() + normalized_context.urgency.slice(1)
        : '—',
      sub: 'Based on message analysis',
      urgency: normalized_context?.urgency,
    },
    {
      id: 'kpi-mode',
      label: 'Response Mode',
      value: status_path_taken?.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()) || '—',
      sub: 'AI pipeline decision',
    },
  ];

  return (
    <div className="kpi-grid">
      {cards.map(card => (
        <div key={card.id} id={card.id} className="kpi-card">
          <p className="kpi-label">{card.label}</p>
          {card.isConfidence ? (
            <>
              <p className="kpi-value">{card.value}</p>
              {/* Segmented bar */}
              <div className="confidence-bar" title={`${card.score}% — ${card.sub}`}>
                <div
                  className="confidence-bar-fill"
                  style={{
                    width: `${card.score}%`,
                    background: barColor(card.score),
                  }}
                />
                {/* Threshold tick marks */}
                <span className="conf-tick" style={{ left: '45%' }} title="Weak threshold" />
                <span className="conf-tick conf-tick--strong" style={{ left: '72%' }} title="Strong threshold" />
              </div>
              <p className="kpi-sub" style={{ color: barColor(card.score), fontWeight: 600 }}>
                {card.sub}
              </p>
            </>
          ) : (
            <>
              <p className={`kpi-value ${card.urgency === 'high' ? 'kpi-value--red' : card.urgency === 'low' ? 'kpi-value--green' : ''}`}>
                {card.value}
              </p>
              <p className="kpi-sub">{card.sub}</p>
            </>
          )}
        </div>
      ))}
    </div>
  );
}
