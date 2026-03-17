import React from 'react';
import './Header.css';

const STELLANTIS_BRANDS = ['Abarth', 'Alfa Romeo', 'Chrysler', 'Citroën', 'Dodge', 'DS', 'Fiat', 'Jeep', 'Lancia', 'Maserati', 'Opel', 'Peugeot', 'Ram', 'Vauxhall'];

export default function Header({ activeTab, setActiveTab, health }) {
  return (
    <header className="header">
      <div className="header-inner">
        {/* Logo area */}
        <div className="header-brand">
          <a
            href="https://www.stellantis.com/"
            target="_blank"
            rel="noopener noreferrer"
            className="stellantis-logo-link"
            aria-label="Open Stellantis website"
          >
            <img
              src="https://commons.wikimedia.org/wiki/File:Stellantis.svg"
              alt="Stellantis logo"
              className="stellantis-logo-img"
            />
          </a>

          <div className="brand-text">
            <span className="brand-name">Stellantis</span>
            <span className="brand-sub">SAV Agent <span className="brand-badge">5</span></span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="header-nav">
          <button
            id="tab-process"
            className={`nav-btn ${activeTab === 'process' ? 'nav-btn--active' : ''}`}
            onClick={() => setActiveTab('process')}
          >
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
            </svg>
            Process Ticket
          </button>
          <button
            id="tab-ingest"
            className={`nav-btn ${activeTab === 'ingest' ? 'nav-btn--active' : ''}`}
            onClick={() => setActiveTab('ingest')}
          >
            <svg width="16" height="16" viewBox="0 0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
              <polyline points="14,2 14,8 20,8" />
              <line x1="12" y1="18" x2="12" y2="12" />
              <line x1="9" y1="15" x2="15" y2="15" />
            </svg>
            Knowledge Base
          </button>
        </nav>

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
          {[...STELLANTIS_BRANDS, ...STELLANTIS_BRANDS].map((b, i) => (
            <span key={i} className="ticker-brand">{b}</span>
          ))}
        </div>
      </div>
    </header>
  );
}