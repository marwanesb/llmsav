import React, { useState, useEffect } from 'react';
import './App.css';
import { checkHealth } from './api/client';
import UserPage from './components/UserPage';
import AdminPage from './components/AdminPage';

export default function App() {
  const [role, setRole] = useState('user'); // 'user' | 'admin'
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
            <div className="stellantis-logo">
              <svg width="36" height="36" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="50" cy="50" r="48" stroke="#002F6C" strokeWidth="4" fill="white" />
                <text x="50" y="62" textAnchor="middle" fill="#002F6C" fontSize="28" fontWeight="700" fontFamily="Inter, sans-serif">S</text>
              </svg>
            </div>
            <div className="brand-text">
              <span className="brand-name">Stellantis</span>
              <span className="brand-sub">SAV Agent <span className="brand-badge">5</span></span>
            </div>
          </div>

          {/* Role switcher in center */}
          <div className="role-switcher">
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
          </div>

          {/* Health indicator */}
          <div className="header-status">
            <span className={`status-dot ${health === 'online' ? 'status-dot--online' : health === 'offline' ? 'status-dot--offline' : 'status-dot--pending'}`} />
            <span className="status-label">
              {health === 'online' ? 'API Online' : health === 'offline' ? 'API Offline' : 'Checking…'}
            </span>
          </div>
        </div>

        {/* Scrolling brand ticker */}
        <div className="brands-ticker">
          <div className="brands-ticker-inner">
            {['Abarth', 'Alfa Romeo', 'Chrysler', 'Citroën', 'Dodge', 'DS', 'Fiat', 'Jeep', 'Lancia', 'Maserati', 'Opel', 'Peugeot', 'Ram', 'Vauxhall',
              'Abarth', 'Alfa Romeo', 'Chrysler', 'Citroën', 'Dodge', 'DS', 'Fiat', 'Jeep', 'Lancia', 'Maserati', 'Opel', 'Peugeot', 'Ram', 'Vauxhall'].map((b, i) => (
                <span key={i} className="ticker-brand">{b}</span>
              ))}
          </div>
        </div>
      </header>

      {/* ─── Main ─── */}
      <main className="app-main">
        {role === 'user' ? <UserPage /> : <AdminPage />}
      </main>

      {/* ─── Footer ─── */}
      <footer className="app-footer">
        <div className="footer-inner">
          <span>© 2025 Stellantis — LLM SAV Agents</span>
        </div>
      </footer>
    </div>
  );
}
