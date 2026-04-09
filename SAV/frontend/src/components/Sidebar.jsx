import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import './Sidebar.css';

export default function Sidebar({ health }) {
  const location = useLocation();
  
  // Hide sidebar if we are on the customer portal (root or /portal)
  const isPortal = location.pathname === '/' || location.pathname === '/portal';
  
  if (isPortal) return null;

  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="sidebar-logo">
          <div className="logo-icon">S</div>
          <span className="logo-text">SAV Assist</span>
        </div>
      </div>

      <nav className="sidebar-nav">
        <div className="nav-section-label">Operations</div>
        <NavLink 
          to="/admin" 
          className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
            <polyline points="22,6 12,13 2,6" />
          </svg>
          Ticket Inbox
        </NavLink>

        <div className="nav-spacer"></div>

        <div className="nav-section-label">System</div>
        <NavLink 
          to="/portal" 
          className="sidebar-link portal-link"
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
            <circle cx="12" cy="7" r="4" />
          </svg>
          Customer Portal
        </NavLink>
      </nav>

      <div className="sidebar-footer">
        <div className={`health-badge ${health === 'online' ? 'online' : health === 'offline' ? 'offline' : 'pending'}`}>
          <span className="dot"></span>
          <span className="label">API {health}</span>
        </div>
      </div>
    </aside>
  );
}
