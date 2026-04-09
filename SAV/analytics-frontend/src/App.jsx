import React, { useState, useEffect } from 'react';
import { RefreshCw, Moon, Sun, Activity } from 'lucide-react';
import { useMetrics } from './hooks/useMetrics';
import { KPIGrid } from './components/KPIGrid';
import { ChartsGrid } from './components/ChartsGrid';
import { AgentPerformance } from './components/AgentPerformance';

function App() {
  const [days, setDays] = useState(7);
  const [grouping, setGrouping] = useState('daily');
  const [isDark, setIsDark] = useState(true);

  const { data, loading, error, lastRefreshed, refetch } = useMetrics(days, grouping);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
  }, [isDark]);

  return (
    <div className="dashboard-container">
      <header className="dashboard-header">
        <div className="header-left">
          <div className="title-section">
            <Activity className="text-accent-primary" size={32} />
            <h1 className="header-title">SAV Analytics</h1>
          </div>
          <p className="text-muted mt-1 text-sm">
            Real-time insights for the automated pipeline
            {lastRefreshed && ` • Last updated: ${lastRefreshed.toLocaleTimeString()}`}
          </p>
        </div>

        <div className="header-controls">
          <select 
            className="select-dropdown"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
          >
            <option value={1}>Last 24 Hours</option>
            <option value={7}>Last 7 Days</option>
            <option value={30}>Last 30 Days</option>
            <option value={90}>Last 90 Days</option>
          </select>

          <select
            className="select-dropdown"
            value={grouping}
            onChange={(e) => setGrouping(e.target.value)}
          >
            <option value="daily">Daily</option>
            <option value="weekly">Weekly</option>
            <option value="monthly">Monthly</option>
          </select>

          <button 
            className={`icon-btn ${loading ? 'refreshing' : ''}`} 
            onClick={refetch}
            title="Refresh Data"
            disabled={loading}
          >
            <RefreshCw size={20} />
          </button>

          <button 
            className="icon-btn" 
            onClick={() => setIsDark(!isDark)}
            title="Toggle Theme"
          >
            {isDark ? <Sun size={20} /> : <Moon size={20} />}
          </button>
        </div>
      </header>

      {error && (
        <div className="glass-panel status-danger" style={{ padding: '1rem', marginBottom: '1rem' }}>
          <p style={{ color: 'var(--status-danger)', fontWeight: 500 }}>
            Unable to connect to live backend ({error}). Displaying fallback analytics.
          </p>
        </div>
      )}

      {loading && !data.kpis ? (
        <div className="flex items-center justify-center h-64">
          <RefreshCw className="animate-spin text-accent-primary" size={48} />
        </div>
      ) : (
        <>
          <KPIGrid kpis={data.kpis} />
          <AgentPerformance agents={data.agents} />
          <ChartsGrid charts={data.charts} categories={data.categories} />
        </>
      )}
    </div>
  );
}

export default App;
