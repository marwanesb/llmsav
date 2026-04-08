import React from 'react';
import './KPICard.css';

/**
 * KPI Card Component - Displays a single key performance indicator with:
 * - Value with visual formatting
 * - Label describing the metric
 * - Target indicator (met/miss visualization)
 * - Trend or status badge
 * - Optional icon
 */
export const KPICard = ({
  label,
  value,
  unit = '',
  target = null,
  targetDirection = 'gte', // 'gte' = greater than or equal, 'lte' = less than or equal
  status = null, // 'good', 'warning', 'critical'
  icon = null,
  trend = null, // { value: number, direction: 'up' | 'down' }
  subtitle = null,
  onClick = null,
}) => {
  // Determine status based on target if not explicitly provided
  let resolvedStatus = status;
  if (!resolvedStatus && target !== null) {
    if (targetDirection === 'gte') {
      resolvedStatus = value >= target ? 'good' : 'warning';
    } else if (targetDirection === 'lte') {
      resolvedStatus = value <= target ? 'good' : 'warning';
    }
  }

  return (
    <div 
      className={`kpi-card kpi-card--${resolvedStatus || 'neutral'}`}
      onClick={onClick}
      role={onClick ? 'button' : 'presentation'}
    >
      {/* Header with icon and label */}
      <div className="kpi-header">
        {icon && (
          <div className="kpi-icon">
            {typeof icon === 'string' ? (
              <span className="kpi-icon-emoji">{icon}</span>
            ) : (
              icon
            )}
          </div>
        )}
        <div className="kpi-label-area">
          <div className="kpi-label">{label}</div>
          {subtitle && <div className="kpi-subtitle">{subtitle}</div>}
        </div>
      </div>

      {/* Main value */}
      <div className="kpi-value-section">
        <div className="kpi-value">
          {typeof value === 'number' && !Number.isInteger(value)
            ? value.toFixed(2)
            : value}
          {unit && <span className="kpi-unit">{unit}</span>}
        </div>

        {/* Target indicator */}
        {target !== null && (
          <div className="kpi-target">
            Target: {target}{unit}
          </div>
        )}
      </div>

      {/* Trend or status badge */}
      {trend && (
        <div className={`kpi-trend kpi-trend--${trend.direction || 'neutral'}`}>
          <span className="kpi-trend-icon">
            {trend.direction === 'up' ? '↑' : trend.direction === 'down' ? '↓' : '•'}
          </span>
          {trend.value && <span className="kpi-trend-value">{trend.value}</span>}
          {trend.label && <span className="kpi-trend-label">{trend.label}</span>}
        </div>
      )}

      {/* Status indicator dot */}
      {resolvedStatus && (
        <div className={`kpi-status-indicator kpi-status--${resolvedStatus}`} />
      )}
    </div>
  );
};

/**
 * Gauge Card Component - Displays a visual gauge for percentage metrics
 */
export const GaugeCard = ({
  label,
  percentage,
  target = 85,
  size = 'medium', // small, medium, large
  icon = null,
  unit = '%',
  subtitle = null,
}) => {
  const radius = size === 'small' ? 40 : size === 'large' ? 80 : 60;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (percentage / 100) * circumference;

  const status = percentage >= target ? 'good' : percentage >= target - 15 ? 'warning' : 'critical';

  return (
    <div className={`gauge-card gauge-card--${size}`}>
      <div className="gauge-header">
        {icon && <span className="gauge-icon">{icon}</span>}
        <div>
          <div className="gauge-label">{label}</div>
          {subtitle && <div className="gauge-subtitle">{subtitle}</div>}
        </div>
      </div>

      <div className="gauge-svg-container">
        <svg width={radius * 2} height={radius * 2} className={`gauge-svg gauge-svg--${status}`}>
          {/* Background circle */}
          <circle
            cx={radius}
            cy={radius}
            r={radius - 10}
            fill="none"
            stroke="#e2e8f0"
            strokeWidth="8"
          />
          {/* Target line */}
          <circle
            cx={radius}
            cy={radius}
            r={radius - 10}
            fill="none"
            stroke="#cbd5e1"
            strokeWidth="2"
            strokeDasharray={`${(target / 100) * circumference} ${circumference}`}
            opacity="0.5"
          />
          {/* Progress circle */}
          <circle
            cx={radius}
            cy={radius}
            r={radius - 10}
            fill="none"
            stroke={
              status === 'good'
                ? '#10b981'
                : status === 'warning'
                ? '#f59e0b'
                : '#ef4444'
            }
            strokeWidth="8"
            strokeDasharray={`${circumference - offset} ${offset}`}
            strokeLinecap="round"
            transform={`rotate(-90 ${radius} ${radius})`}
            style={{ transition: 'all 0.5s ease' }}
          />
        </svg>

        {/* Center text */}
        <div className="gauge-text">
          <div className="gauge-percentage">{percentage}{unit}</div>
          <div className="gauge-target">target: {target}{unit}</div>
        </div>
      </div>

      {/* Status badge */}
      <div className={`gauge-status-badge gauge-status--${status}`}>
        {status === 'good' ? '✓ On target' : status === 'warning' ? '⚠ Close' : '✗ Below'}
      </div>
    </div>
  );
};

/**
 * Compact KPI Badge - Minimal display for smaller spaces
 */
export const CompactKPI = ({
  label,
  value,
  unit = '',
  status = null,
  icon = null,
}) => {
  return (
    <div className={`compact-kpi compact-kpi--${status || 'neutral'}`}>
      {icon && <span className="compact-kpi-icon">{icon}</span>}
      <div className="compact-kpi-content">
        <div className="compact-kpi-label">{label}</div>
        <div className="compact-kpi-value">
          {typeof value === 'number' && !Number.isInteger(value)
            ? value.toFixed(1)
            : value}
          {unit && <span className="compact-kpi-unit">{unit}</span>}
        </div>
      </div>
    </div>
  );
};
