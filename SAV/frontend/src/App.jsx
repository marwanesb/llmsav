import React, { useState, useEffect } from 'react';
import './App.css';
import { checkHealth } from './api/client';
import UserPage from './components/UserPage';
import AdminPage from './components/AdminPage';

// ─── Error Boundary: prevents blank page on crash ───────────────────────────
class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, info) {
    console.error('[ErrorBoundary] App crashed:', error, info);
  }

  handleRecover = () => {
    // Clear potentially corrupt state and reload
    try {
      localStorage.removeItem('sav_cached_tickets');
    } catch {}
    this.setState({ hasError: false, error: null });
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div style={{
          display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
          height: '100vh', background: '#f8fafc', gap: '16px', fontFamily: 'sans-serif'
        }}>
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="1.5">
            <circle cx="12" cy="12" r="10" />
            <line x1="12" y1="8" x2="12" y2="12" />
            <line x1="12" y1="16" x2="12.01" y2="16" />
          </svg>
          <h2 style={{ color: '#1e293b', margin: 0 }}>Something went wrong</h2>
          <p style={{ color: '#64748b', margin: 0, fontSize: '14px' }}>
            {this.state.error?.message || 'An unexpected error occurred.'}
          </p>
          <button
            onClick={this.handleRecover}
            style={{
              marginTop: '8px', padding: '10px 24px', background: '#002F6C', color: 'white',
              border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: '600', fontSize: '14px'
            }}
          >
            Reload App
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

function AppContent() {
  const [role, setRole] = useState('admin'); // 'user' | 'admin'
  const [initialTicketId, setInitialTicketId] = useState(null);
  const [health, setHealth] = useState('pending');

  useEffect(() => {
    async function pingHealth() {
      try {
        const data = await checkHealth();
        setHealth(data?.status === 'online' ? 'online' : 'offline');
      } catch {
        setHealth('offline');
      }
    }
    pingHealth();
    const interval = setInterval(pingHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="app">
      {/* ─── Header ─── */}
      <header className="header">
        <div className="header-inner">
          {/* Brand */}
          <div className="header-brand">
            <div className="brand-text">
              <span className="brand-name">Service ISTM</span>
            </div>
          </div>

          {/* Role switcher in center */}
          <div className="role-switcher">

            <button
              id="role-admin-btn"
              className={`role-btn ${role === 'admin' ? 'role-btn--active role-btn--admin' : ''}`}
              onClick={() => setRole('admin')}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
              </svg>
              Admin Panel
            </button>

            <button
              id="role-user-btn"
              className={`role-btn ${role === 'user' ? 'role-btn--active' : ''}`}
              onClick={() => setRole('user')}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                <circle cx="12" cy="7" r="4" />
              </svg>
              Customer Portal
            </button>

          </div>

          {/* Health indicator */}
          <div className="header-status">
            <span className={`status-dot ${health === 'online' ? 'status-dot--online' : health === 'offline' ? 'status-dot--offline' : 'status-dot--pending'}`} />
            <span className="status-label">
              {health === 'online' ? 'API Online' : health === 'offline' ? 'API Offline' : 'Checking…'}
            </span>
          </div>
        </div>

      </header>


      {/* ─── Main ─── */}
      <main className="app-main">
        {role === 'user'
          ? <UserPage onSwitchRole={(id) => { setRole('admin'); setInitialTicketId(id); }} />
          : <AdminPage onSwitchRole={() => { setRole('user'); setInitialTicketId(null); }} initialTicketId={initialTicketId} />
        }
      </main>

      {/* ─── Footer ─── */}
      <footer className="app-footer">
        <div className="footer-inner">
          <span>© 2025 — LLM SAV Agents</span>
        </div>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <AppContent />
    </ErrorBoundary>
  );
}

