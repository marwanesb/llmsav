import React from 'react';
import './KPICards.css';

export default function KPICards({ result }) {
  const { detected_language, normalized_context, match_result, status_path_taken } = result;
  const confidence = Math.round((match_result?.confidence_score || 0) * 100);

  const LANG_NAMES = { fr: 'French 🇫🇷', en: 'English 🇬🇧', es: 'Spanish 🇪🇸', de: 'German 🇩🇪', it: 'Italian 🇮🇹', ar: 'Arabic 🇲🇦' };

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
      sub: match_result?.match_status?.replace(/_/g, ' ') || '—',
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
              <div className="confidence-bar">
                <div
                  className="confidence-bar-fill"
                  style={{
                    width: `${card.score}%`,
                    background: card.score >= 70 ? '#10b981' : card.score >= 45 ? '#f59e0b' : '#ef4444'
                  }}
                />
              </div>
            </>
          ) : (
            <p className={`kpi-value ${card.urgency === 'high' ? 'kpi-value--red' : card.urgency === 'low' ? 'kpi-value--green' : ''}`}>
              {card.value}
            </p>
          )}
          <p className="kpi-sub">{card.sub}</p>
        </div>
      ))}
    </div>
  );
}
