import React, { useState, useEffect } from 'react';
import './App.css';
import { checkHealth } from './api/client';
import UserPage from './components/UserPage';
import AdminPage from './components/AdminPage';
import AnalyticsDashboard from './components/AnalyticsDashboard';

export default function App() {
  const [role, setRole] = useState('admin'); // 'user' | 'admin'
  const [adminView, setAdminView] = useState('tickets'); // 'tickets' | 'analytics'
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
              id="role-user-btn"
              className={`role-btn ${role === 'user' ? 'role-btn--active' : ''}`}
              onClick={() => {
                setRole('user');
                setAdminView('tickets');
              }}
            >
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                <circle cx="12" cy="7" r="4" />
              </svg>
              Customer Portal
            </button>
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

            {/* Admin view switcher - only show when in admin role */}
            {role === 'admin' && (
              <div className="admin-view-switcher">
                <button
                  className={`view-btn ${adminView === 'tickets' ? 'view-btn--active' : ''}`}
                  onClick={() => setAdminView('tickets')}
                  title="View ticket inbox"
                >
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
                  </svg>
                  Inbox
                </button>
                <button
                  className={`view-btn ${adminView === 'analytics' ? 'view-btn--active' : ''}`}
                  onClick={() => setAdminView('analytics')}
                  title="View performance analytics"
                >
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <line x1="12" y1="2" x2="12" y2="22" />
                    <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
                  </svg>
                  Analytics
                </button>
              </div>
            )}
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
          ? <UserPage onSwitchRole={() => setRole('admin')} />
          : adminView === 'analytics'
          ? <AnalyticsDashboard onBackToTickets={() => setAdminView('tickets')} />
          : <AdminPage onViewAnalytics={() => setAdminView('analytics')} />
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
