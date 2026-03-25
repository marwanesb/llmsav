import React, { useState } from 'react';
import './UserPage.css';
import TicketForm from './TicketForm';

export default function UserPage() {
  return (
    <div className="user-page">
      {/* Welcome hero */}
      <div className="user-hero">
        <div className="user-hero-inner">
          <div className="user-hero-icon">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="1.5">
              <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
              <circle cx="12" cy="7" r="4" />
            </svg>
          </div>
          <div>
            <h1 className="user-hero-title">Customer Support Portal</h1>
            <p className="user-hero-sub">
              Experiencing an issue with your vehicle? Tell us about it and our team will respond with a personalised solution.
            </p>
          </div>
        </div>
        <div className="user-promise-bar">
          {[
            { icon: '', text: 'Fast Response' },
            { icon: '', text: 'Warranty Coverage' },
            { icon: '', text: 'AI-Powered Support' },
            { icon: '', text: 'Multilingual' },
          ].map(item => (
            <div key={item.text} className="promise-item">
              <span className="promise-icon">{item.icon}</span>
              <span className="promise-text">{item.text}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="user-content">
        <div className="user-form-col">
          <TicketForm mode="user" loading={false} />
        </div>
        <div className="user-info-col">
          <InfoCard />
        </div>
      </div>
    </div>
  );
}

function InfoCard() {
  return (
    <div className="info-sidebar">
      <div className="info-block">
        <h3 className="info-block-title">What to include</h3>
        <ul className="info-list">
          {[
            'Your VIN (17-character code on dashboard/door frame)',
            'Vehicle model, year, and approximate mileage',
            'A clear description of the problem',
            'When the issue first appeared',
            'Any error codes displayed on the instrument panel',
          ].map(item => (
            <li key={item} className="info-list-item">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="2.5" style={{ flexShrink: 0, marginTop: 2 }}>
                <polyline points="20,6 9,17 4,12" />
              </svg>
              {item}
            </li>
          ))}
        </ul>
      </div>

      <div className="info-block info-block--blue">
        <h3 className="info-block-title">Supported brands</h3>
        <div className="brand-pills">
          {['Toyota', 'Volkswagen', 'Ford', 'Honda', 'Hyundai', 'Nissan', 'Chevrolet', 'Kia', 'Mercedes-Benz', 'BMW', 'Audi', 'Tesla', 'Renault', 'Peugeot', 'Fiat', 'Jeep'].map(b => (
            <span key={b} className="brand-pill">{b}</span>
          ))}
        </div>
      </div>

      <div className="info-block info-block--green">
        <div className="emergency-header">
          <span className="emergency-dot" />
          <h3 className="info-block-title" style={{ color: '#166534' }}>Emergency?</h3>
        </div>
        <p className="emergency-text">
          If your vehicle is immobilised on the road, contact our 24/7 breakdown assistance hotline immediately for priority support.
        </p>
        <div className="emergency-number">🆘 0800 123 456</div>
      </div>
    </div>
  );
}
