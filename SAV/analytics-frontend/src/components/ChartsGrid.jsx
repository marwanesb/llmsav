import React, { useMemo } from 'react';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, Legend, Cell, ComposedChart, Line
} from 'recharts';

export const ChartsGrid = ({ charts, categories }) => {
  if (!charts || charts.length === 0) return null;

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="custom-tooltip">
          <p className="tooltip-label">{label}</p>
          {payload.map((entry, index) => (
            <div key={index} className="tooltip-item" style={{ color: entry.color }}>
              <span className="font-medium">{entry.name}:</span> {entry.value}
            </div>
          ))}
        </div>
      );
    }
    return null;
  };

  const COLORS = {
    primary: 'var(--accent-primary)',
    secondary: 'var(--accent-secondary)',
    success: 'var(--status-success)',
    warning: 'var(--status-warning)',
    danger: 'var(--status-danger)',
    text: 'var(--text-primary)',
    grid: 'var(--chart-grid)',
  };

  const defaultProps = {
    margin: { top: 10, right: 30, left: 0, bottom: 0 }
  };

  // Convert categories object to array for PieChart / BarChart
  const catData = Object.entries(categories || {}).map(([name, value]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    value
  }));

  return (
    <div className="charts-grid">
      {/* Email Volume Chart */}
      <div className="glass-panel chart-panel full-width">
        <div className="chart-header">
          <h3 className="chart-title">Email Volume Trend</h3>
        </div>
        <div className="chart-container" style={{ minHeight: '300px' }}>
          <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={300}>
            <AreaChart data={charts} {...defaultProps}>
              <defs>
                <linearGradient id="colorTotal" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={COLORS.primary} stopOpacity={0.8}/>
                  <stop offset="95%" stopColor={COLORS.primary} stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={COLORS.grid} />
              <XAxis dataKey="date" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <YAxis stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="total_emails_processed" name="Total Emails" stroke={COLORS.primary} strokeWidth={3} fillOpacity={1} fill="url(#colorTotal)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Processing Metrics (Success/Failed/Auto) */}
      <div className="glass-panel chart-panel">
        <div className="chart-header">
          <h3 className="chart-title">Processing Outcomes</h3>
        </div>
        <div className="chart-container" style={{ minHeight: '300px' }}>
          <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={300}>
            <BarChart data={charts} {...defaultProps}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={COLORS.grid} />
              <XAxis dataKey="date" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <YAxis stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ color: 'var(--text-secondary)' }} />
              <Bar dataKey="emails_successful" name="Success" stackId="a" fill={COLORS.success} />
              <Bar dataKey="emails_failed" name="Failed" stackId="a" fill={COLORS.danger} />
              <Bar dataKey="escalated_count" name="Escalated" stackId="a" fill={COLORS.warning} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Response Latency */}
      <div className="glass-panel chart-panel">
        <div className="chart-header">
          <h3 className="chart-title">IA Response Latency (s)</h3>
        </div>
        <div className="chart-container" style={{ minHeight: '300px' }}>
          <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={300}>
            <AreaChart data={charts} {...defaultProps}>
              <defs>
                <linearGradient id="colorLatency" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={COLORS.secondary} stopOpacity={0.8}/>
                  <stop offset="95%" stopColor={COLORS.secondary} stopOpacity={0}/>
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={COLORS.grid} />
              <XAxis dataKey="date" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <YAxis stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <Tooltip content={<CustomTooltip />} />
              <Area type="monotone" dataKey="avg_response_latency" name="Latency" stroke={COLORS.secondary} strokeWidth={3} fillOpacity={1} fill="url(#colorLatency)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* OCR Confidence vs Success Rate (Composed) */}
      <div className="glass-panel chart-panel full-width">
        <div className="chart-header">
          <h3 className="chart-title">Quality Metrics (OCR & Target Success)</h3>
        </div>
        <div className="chart-container" style={{ minHeight: '350px' }}>
          <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={350}>
            <ComposedChart data={charts} {...defaultProps}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} stroke={COLORS.grid} />
              <XAxis dataKey="date" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <YAxis yAxisId="left" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} domain={[0, 1]} />
              <YAxis yAxisId="right" orientation="right" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <Tooltip content={<CustomTooltip />} />
              <Legend wrapperStyle={{ color: 'var(--text-secondary)' }} />
              <Bar yAxisId="left" dataKey="ocr_confidence_avg" name="OCR Quality (0-1)" fill={COLORS.primary} barSize={20} />
              <Line yAxisId="right" type="monotone" dataKey="automatic_processing_count" name="Automated Count" stroke={COLORS.success} strokeWidth={3} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Categories Breakdown */}
      <div className="glass-panel chart-panel">
        <div className="chart-header">
          <h3 className="chart-title">Incident Categories</h3>
        </div>
        <div className="chart-container" style={{ minHeight: '350px' }}>
          <ResponsiveContainer width="100%" height="100%" minWidth={0} minHeight={350}>
            <BarChart data={catData} layout="vertical" margin={{ top: 5, right: 30, left: 40, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke={COLORS.grid} />
              <XAxis type="number" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <YAxis type="category" dataKey="name" stroke="var(--chart-text)" tick={{fill: 'var(--chart-text)'}} />
              <Tooltip content={<CustomTooltip />} />
              <Bar dataKey="value" name="Tickets" fill={COLORS.secondary} radius={[0, 4, 4, 0]}>
                {catData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={index % 2 === 0 ? COLORS.primary : COLORS.secondary} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
};
