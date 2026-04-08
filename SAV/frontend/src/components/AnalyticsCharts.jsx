import React from 'react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  AreaChart,
  Area,
} from 'recharts';
import './AnalyticsCharts.css';

/**
 * Email Volume Chart - Line chart showing emails processed over time
 */
export const EmailVolumeChart = ({
  data,
  title = "Emails Processed",
  height = 300
}) => {
  if (!data || data.length === 0) {
    return <ChartPlaceholder title={title} />;
  }

  // Transform data for display
  const chartData = data.map(d => ({
    ...d,
    date: new Date(d.metric_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
  }));

  return (
    <div className="analytics-chart-container">
      <h3 className="chart-title">{title}</h3>
      <ResponsiveContainer width="100%" height={height}>
        <AreaChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="colorEmails" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#2563eb" stopOpacity={0.8} />
              <stop offset="95%" stopColor="#2563eb" stopOpacity={0.1} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis
            dataKey="date"
            stroke="#9ca3af"
            style={{ fontSize: '12px' }}
          />
          <YAxis
            stroke="#9ca3af"
            style={{ fontSize: '12px' }}
          />
          <Tooltip 
            contentStyle={{
              background: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
              padding: '8px 12px',
            }}
            labelStyle={{ color: '#111827' }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Area
            type="monotone"
            dataKey="total_emails_processed"
            stroke="#2563eb"
            strokeWidth={2}
            fillOpacity={1}
            fill="url(#colorEmails)"
            name="Total Processed"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

/**
 * Processing Metrics Chart - Multiple metrics over time
 */
export const ProcessingMetricsChart = ({
  data,
  title = "Processing Performance",
  height = 300,
}) => {
  if (!data || data.length === 0) {
    return <ChartPlaceholder title={title} />;
  }

  const chartData = data.map(d => ({
    ...d,
    date: new Date(d.metric_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
  }));

  return (
    <div className="analytics-chart-container">
      <h3 className="chart-title">{title}</h3>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis dataKey="date" stroke="#9ca3af" style={{ fontSize: '12px' }} />
          <YAxis stroke="#9ca3af" style={{ fontSize: '12px' }} />
          <Tooltip 
            contentStyle={{
              background: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
              padding: '8px 12px',
            }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Line
            type="monotone"
            dataKey="automatic_processing_rate"
            stroke="#10b981"
            strokeWidth={2}
            name="Auto Processing Rate (%)"
            dot={{ fill: '#10b981', r: 4 }}
            activeDot={{ r: 6 }}
          />
          <Line
            type="monotone"
            dataKey="escalation_rate"
            stroke="#f59e0b"
            strokeWidth={2}
            name="Escalation Rate (%)"
            dot={{ fill: '#f59e0b', r: 4 }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

/**
 * Latency Chart - Response latency over time
 */
export const LatencyChart = ({
  data,
  title = "Response Latency",
  target = 30,
  height = 300,
}) => {
  if (!data || data.length === 0) {
    return <ChartPlaceholder title={title} />;
  }

  const chartData = data.map(d => ({
    ...d,
    date: new Date(d.metric_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    target: target,
  }));

  return (
    <div className="analytics-chart-container">
      <h3 className="chart-title">{title} (Target: {target}s)</h3>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis dataKey="date" stroke="#9ca3af" style={{ fontSize: '12px' }} />
          <YAxis stroke="#9ca3af" style={{ fontSize: '12px' }} label={{ value: 'Seconds', angle: -90, position: 'insideLeft' }} />
          <Tooltip 
            contentStyle={{
              background: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
              padding: '8px 12px',
            }}
            formatter={(value) => `${value.toFixed(2)}s`}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />

          {/* Target line reference */}
          <Line
            type="monotone"
            dataKey="target"
            stroke="#cbd5e1"
            strokeWidth={2}
            strokeDasharray="5 5"
            name={`Target (${target}s)`}
            dot={false}
          />

          {/* Avg latency line */}
          <Line
            type="monotone"
            dataKey="avg_response_latency"
            stroke="#2563eb"
            strokeWidth={2}
            name="Avg Response Time"
            dot={{ fill: '#2563eb', r: 4 }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

/**
 * Category Breakdown - Pie chart showing incident types
 */
export const CategoryBreakdownChart = ({
  data,
  title = "Incidents by Category",
  height = 300,
}) => {
  if (!data || Object.keys(data).length === 0) {
    return <ChartPlaceholder title={title} />;
  }

  const COLORS = [
    '#002F6C',
    '#2563eb',
    '#06b6d4',
    '#10b981',
    '#f59e0b',
    '#ef4444',
    '#8b5cf6',
    '#ec4899',
  ];

  // Transform data for pie chart
  const chartData = Object.entries(data).map(([name, value]) => ({
    name,
    value,
  }));

  // Custom label for pie
  const renderCustomLabel = (entry) => {
    const total = chartData.reduce((sum, item) => sum + item.value, 0);
    const percent = ((entry.value / total) * 100).toFixed(1);
    return `${percent}%`;
  };

  return (
    <div className="analytics-chart-container">
      <h3 className="chart-title">{title}</h3>
      <ResponsiveContainer width="100%" height={height}>
        <PieChart>
          <Pie
            data={chartData}
            cx="50%"
            cy="50%"
            labelLine={true}
            label={renderCustomLabel}
            outerRadius={100}
            fill="#8884d8"
            dataKey="value"
          >
            {chartData.map((entry, index) => (
              <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              background: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
              padding: '8px 12px',
            }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
};

/**
 * Success vs Failure Chart - Bar chart
 */
export const SuccessRateChart = ({
  data,
  title = "Processing Success Rate",
  height = 300,
}) => {
  if (!data || data.length === 0) {
    return <ChartPlaceholder title={title} />;
  }

  const chartData = data.map(d => ({
    ...d,
    date: new Date(d.metric_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    successful: d.emails_successful || 0,
    failed: d.emails_failed || 0,
  }));

  return (
    <div className="analytics-chart-container">
      <h3 className="chart-title">{title}</h3>
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis dataKey="date" stroke="#9ca3af" style={{ fontSize: '12px' }} />
          <YAxis stroke="#9ca3af" style={{ fontSize: '12px' }} />
          <Tooltip 
            contentStyle={{
              background: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
              padding: '8px 12px',
            }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Bar dataKey="successful" fill="#10b981" name="Successful" radius={[8, 8, 0, 0]} />
          <Bar dataKey="failed" fill="#ef4444" name="Failed" radius={[8, 8, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
};

/**
 * OCR Confidence Chart - Line chart
 */
export const OCRConfidenceChart = ({
  data,
  title = "OCR Confidence Score",
  target = 0.9,
  height = 300,
}) => {
  if (!data || data.length === 0) {
    return <ChartPlaceholder title={title} />;
  }

  const chartData = data.map(d => ({
    ...d,
    date: new Date(d.metric_date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    target: target,
  }));

  return (
    <div className="analytics-chart-container">
      <h3 className="chart-title">{title} (Target: {(target * 100).toFixed(0)}%)</h3>
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
          <XAxis dataKey="date" stroke="#9ca3af" style={{ fontSize: '12px' }} />
          <YAxis
            stroke="#9ca3af"
            style={{ fontSize: '12px' }}
            domain={[0, 1]}
            label={{ value: 'Confidence', angle: -90, position: 'insideLeft' }}
          />
          <Tooltip 
            contentStyle={{
              background: '#ffffff',
              border: '1px solid #e5e7eb',
              borderRadius: '8px',
              padding: '8px 12px',
            }}
            formatter={(value) => (value * 100).toFixed(2) + '%'}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />

          {/* Target line reference */}
          <Line
            type="monotone"
            dataKey="target"
            stroke="#cbd5e1"
            strokeWidth={2}
            strokeDasharray="5 5"
            name={`Target (${(target * 100).toFixed(0)}%)`}
            dot={false}
          />

          {/* Actual line */}
          <Line
            type="monotone"
            dataKey="ocr_confidence_avg"
            stroke="#8b5cf6"
            strokeWidth={2}
            name="Avg Confidence"
            dot={{ fill: '#8b5cf6', r: 4 }}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

/**
 * Placeholder component for empty states
 */
export const ChartPlaceholder = ({ title }) => {
  return (
    <div className="analytics-chart-container">
      <h3 className="chart-title">{title}</h3>
      <div className="chart-placeholder">
        <div className="placeholder-icon">📊</div>
        <p className="placeholder-text">No data available</p>
        <p className="placeholder-subtext">Try adjusting your date range or filters</p>
      </div>
    </div>
  );
};
