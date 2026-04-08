import React, { useState, useEffect, useCallback } from 'react';
import './AnalyticsDashboard.css';
import { KPICard, GaugeCard, CompactKPI } from './KPICard';
import {
  EmailVolumeChart,
  ProcessingMetricsChart,
  LatencyChart,
  CategoryBreakdownChart,
  SuccessRateChart,
  OCRConfidenceChart,
} from './AnalyticsCharts';

/**
 * MODERN ANALYTICS DASHBOARD v2
 * Contemporary design with glassmorphism & dynamic visuals
 */
export default function AnalyticsDashboard({ onBackToTickets }) {
  const [summary, setSummary] = useState(null);
  const [metricsData, setMetricsData] = useState([]);
  const [categoryData, setCategoryData] = useState({});
  const [dateRange, setDateRange] = useState('7days');
  const [grouping, setGrouping] = useState('daily');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(new Date());
  const [isDarkMode, setIsDarkMode] = useState(false);

  const getDateRange = useCallback(() => {
    const end = new Date();
    const daysOffsets = { '24hours': 1, '7days': 7, '30days': 30, '90days': 90 };
    const days = daysOffsets[dateRange] || 7;
    const start = new Date(end.getTime() - days * 24 * 60 * 60 * 1000);
    return {
      start: start.toISOString().split('T')[0],
      end: end.toISOString().split('T')[0],
    };
  }, [dateRange]);

  const fetchAnalyticsData = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const dateRange_val = getDateRange();
      const daysMap = { '24hours': 1, '7days': 7, '30days': 30, '90days': 90 };
      const days = daysMap[dateRange] || 7;

      const [summaryRes, metricsRes, categoryRes] = await Promise.all([
        fetch(`/api/v1/analytics/summary?days=${days}`),
        fetch(
          `/api/v1/analytics/metrics?start_date=${dateRange_val.start}&end_date=${dateRange_val.end}&grouping=${grouping}`
        ),
        fetch(`/api/v1/analytics/categories?days=${days}`),
      ]);

      if (!summaryRes.ok || !metricsRes.ok || !categoryRes.ok) throw new Error('Failed to fetch');

      const [s, m, c] = await Promise.all([summaryRes.json(), metricsRes.json(), categoryRes.json()]);
      setSummary(s.data);
      setMetricsData(m.data);
      setCategoryData(c.data);
      setLastUpdated(new Date());
    } catch (err) {
      setError(err.message || 'Failed to load analytics');
    } finally {
      setIsLoading(false);
    }
  }, [dateRange, grouping, getDateRange]);

  useEffect(() => {
    fetchAnalyticsData();
  }, [fetchAnalyticsData]);

  useEffect(() => {
    const interval = setInterval(fetchAnalyticsData, 5 * 60 * 1000);
    return () => clearInterval(interval);
  }, [fetchAnalyticsData]);

  if (isLoading && !summary) {
    return (
      <div className="analytics-dashboard v2">
        <div className="loading-container">
          <div className="loading-orb"></div>
          <h2>Loading Analytics</h2>
          <p>Gathering your performance metrics...</p>
        </div>
      </div>
    );
  }

  if (error && !summary) {
    return (
      <div className="analytics-dashboard v2">
        <div className="error-container">
          <div className="error-badge">⚠️</div>
          <h2>Error Loading Dashboard</h2>
          <p>{error}</p>
          <button onClick={fetchAnalyticsData} className="btn-retry">Retry</button>
        </div>
      </div>
    );
  }

  // ──── Render: Main Dashboard ────
  return (
    <div className={`analytics-dashboard minimalist ${isDarkMode ? 'dark-mode' : 'light-mode'}`}>
      {/* ════════════════════════════════════ TOP BAR ════════════════════════════════════ */}
      <div className="top-bar">
        <div className="top-bar-left">
          <button className="btn-back-minimal" onClick={onBackToTickets}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <line x1="19" y1="12" x2="5" y2="12" />
              <polyline points="12 19 5 12 12 5" />
            </svg>
          </button>
          <div className="top-bar-title">
            <h2>Analytics</h2>
            <span className="status-dot">Live</span>
          </div>
        </div>
        <div className="top-bar-right">
          <span className="sync-time">{lastUpdated.toLocaleTimeString()}</span>
          <button
            className="btn-theme-minimal"
            onClick={() => setIsDarkMode(!isDarkMode)}
            title={isDarkMode ? 'Light' : 'Dark'}
          >
            {isDarkMode ? '☀️' : '🌙'}
          </button>
        </div>
      </div>

      {/* ════════════════════════════════════ TOOLBAR ════════════════════════════════════ */}
      <div className="toolbar">
        <select value={dateRange} onChange={(e) => setDateRange(e.target.value)} className="select-mini">
          <option value="24hours">24h</option>
          <option value="7days">7d</option>
          <option value="30days">30d</option>
          <option value="90days">90d</option>
        </select>
        <select value={grouping} onChange={(e) => setGrouping(e.target.value)} className="select-mini">
          <option value="daily">Daily</option>
          <option value="weekly">Weekly</option>
          <option value="monthly">Monthly</option>
        </select>
        <button className="btn-refresh-mini" onClick={fetchAnalyticsData} disabled={isLoading}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <polyline points="23 4 23 10 17 10" />
            <polyline points="1 20 1 14 7 14" />
            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" />
          </svg>
        </button>
      </div>

      {/* ════════════════════════════════════ KEY METRICS ════════════════════════════════════ */}
      {summary && (
        <section className="key-metrics">
          <div className="metric-card compact">
            <div className="metric-label">Processed</div>
            <div className="metric-number">{summary.total_emails_processed || 0}</div>
            <div className="metric-icon">📧</div>
          </div>
          <div className="metric-card compact">
            <div className="metric-label">Automation</div>
            <div className="metric-number">{(summary.automatic_processing_rate || 0).toFixed(1)}%</div>
            <div className="metric-status" style={{color: summary.automatic_processing_rate >= 85 ? '#10b981' : '#f97316'}}>●</div>
          </div>
          <div className="metric-card compact">
            <div className="metric-label">Success</div>
            <div className="metric-number">{(summary.success_rate || 0).toFixed(1)}%</div>
            <div className="metric-status" style={{color: summary.success_rate >= 90 ? '#10b981' : '#f97316'}}>●</div>
          </div>
          <div className="metric-card compact">
            <div className="metric-label">Latency</div>
            <div className="metric-number">{Math.round(summary.avg_response_latency || 0)}s</div>
            <div className="metric-status" style={{color: summary.avg_response_latency < 30 ? '#10b981' : '#f97316'}}>●</div>
          </div>
          <div className="metric-card compact">
            <div className="metric-label">OCR Quality</div>
            <div className="metric-number">{((summary.ocr_confidence_avg || 0) * 100).toFixed(0)}%</div>
            <div className="metric-status" style={{color: summary.ocr_confidence_avg > 0.9 ? '#10b981' : '#f97316'}}>●</div>
          </div>
          <div className="metric-card compact">
            <div className="metric-label">Escalations</div>
            <div className="metric-number">{(summary.escalation_rate || 0).toFixed(1)}%</div>
            <div className="metric-status" style={{color: summary.escalation_rate < 15 ? '#10b981' : '#f97316'}}>●</div>
          </div>
        </section>
      )}

      {/* ════════════════════════════════════ VISUALIZATIONS ════════════════════════════════════ */}
      <section className="visualizations">
        <div className="viz-full">
          <h3 className="viz-title">Volume Trend</h3>
          <EmailVolumeChart data={metricsData} height={240} />
        </div>

        <div className="viz-grid">
          <div className="viz-card">
            <h3 className="viz-title">Processing</h3>
            <ProcessingMetricsChart data={metricsData} height={200} />
          </div>
          <div className="viz-card">
            <h3 className="viz-title">Success Rate</h3>
            <SuccessRateChart data={metricsData} height={200} />
          </div>
          <div className="viz-card">
            <h3 className="viz-title">Latency</h3>
            <LatencyChart data={metricsData} height={200} />
          </div>
          <div className="viz-card">
            <h3 className="viz-title">Quality</h3>
            <OCRConfidenceChart data={metricsData} height={200} />
          </div>
        </div>

        <div className="viz-full">
          <h3 className="viz-title">Categories</h3>
          <CategoryBreakdownChart data={categoryData} height={240} />
        </div>
      </section>

      {/* ════════════════════════════════════ FOOTER ════════════════════════════════════ */}
      <footer className="dashboard-footer-minimal">
        <p>Synced {lastUpdated.toLocaleTimeString()} • Auto-refresh enabled</p>
      </footer>
    </div>
  );
}

// ════════════════════════════════════ METRIC TILE COMPONENT ════════════════════════════════════

function MetricTile({ title, value, unit, icon, trend, color, target, inverse }) {
  return (
    <div className={`metric-tile gradient-${color}`}>
      <div className="metric-header">
        <span className="metric-icon">{icon}</span>
        <span className="metric-title">{title}</span>
      </div>
      <div className="metric-body">
        <div className="metric-value">
          <span className="number">{value}</span>
          <span className="unit">{unit}</span>
        </div>
        {target && (
          <div className={`metric-badge ${trend ? 'good' : 'warning'}`}>
            {inverse ? (
              <>
                {value <= target ? '✓' : '⚠'} {value} / {target}
              </>
            ) : (
              <>
                {value >= target ? '✓' : '⚠'} {value} / {target}
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
