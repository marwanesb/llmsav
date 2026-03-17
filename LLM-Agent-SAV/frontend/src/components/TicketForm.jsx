import React, { useState } from 'react';
import './TicketForm.css';
import { addTicket } from '../store/tickets';

const LANGUAGE_OPTIONS = [
  { value: '', label: '🌐 Auto-detect' },
  { value: 'fr', label: '🇫🇷 French' },
  { value: 'en', label: '🇬🇧 English' },
  { value: 'es', label: '🇪🇸 Spanish' },
  { value: 'de', label: '🇩🇪 German' },
  { value: 'it', label: '🇮🇹 Italian' },
  { value: 'ar', label: '🇲🇦 Arabic' },
];

const CATEGORY_OPTIONS = [
  { value: '', label: 'Select category…' },
  { value: 'warranty', label: 'Warranty Claim' },
  { value: 'breakdown', label: 'Vehicle Breakdown' },
  { value: 'maintenance', label: 'Maintenance / Service' },
  { value: 'recall', label: 'Safety Recall' },
  { value: 'billing', label: 'Billing / Invoice' },
  { value: 'software', label: 'Software / Connected Services' },
  { value: 'other', label: 'Other' },
];

const EXAMPLE_MESSAGES = [
  {
    label: 'Peugeot 208 — Won\'t Start',
    text: 'Hello, my 2022 Peugeot 208 has not started since this morning. The battery seems fine as the headlights turn on. There are no error messages on the dashboard. My VIN is VF3CCHNZ1HE123456. I have around 35,000 km on the odometer. Could you please help me?',
    vin: 'VF3CCHNZ1HE123456',
    model: 'Peugeot 208',
    mileage: '35000',
  },
  {
    label: 'Jeep Grand Cherokee — Transmission',
    text: 'My 2021 Jeep Grand Cherokee (VIN 1C4RJFLG3MC500001) is displaying a transmission error code P0730. The vehicle has approximately 52,000 miles and is still under warranty. I need urgent assistance as the car is not drivable.',
    vin: '1C4RJFLG3MC500001',
    model: 'Jeep Grand Cherokee',
    mileage: '52000',
  },
  {
    label: 'Fiat 500 — Air Conditioning',
    text: 'Good morning, I have a 2019 Fiat 500 (VIN ZFA3120000J123456, 28,000 km) and the air conditioning stopped working last week. The fan blows but only warm air comes out. The issue started after a recent service. Please advise on next steps.',
    vin: 'ZFA3120000J123456',
    model: 'Fiat 500',
    mileage: '28000',
  },
];

export default function TicketForm({ onSubmit, loading, mode = 'direct' }) {
  // mode: 'direct' (admin - submits to API) | 'user' (saves to local store)
  const [message, setMessage] = useState('');
  const [vin, setVin] = useState('');
  const [model, setModel] = useState('');
  const [mileage, setMileage] = useState('');
  const [language, setLanguage] = useState('');
  const [category, setCategory] = useState('');
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [charCount, setCharCount] = useState(0);
  const [submitted, setSubmitted] = useState(false);

  function handleMessageChange(e) {
    setMessage(e.target.value);
    setCharCount(e.target.value.length);
  }

  function loadExample(ex) {
    setMessage(ex.text);
    setCharCount(ex.text.length);
    setVin(ex.vin || '');
    setModel(ex.model || '');
    setMileage(ex.mileage || '');
    setShowAdvanced(true);
    setSubmitted(false);
  }

  function handleSubmit(e) {
    e.preventDefault();
    if (!message.trim() || message.trim().length < 10) return;

    const payload = { customer_message: message.trim() };
    if (vin) payload.vin = vin;
    if (model) payload.model = model;
    if (mileage) payload.mileage = parseInt(mileage, 10);
    if (language) payload.language_override = language;
    if (category) payload.category = category;

    if (mode === 'user') {
      // Save to local store for admin to pick up
      addTicket({ ...payload, customerName: 'Anonymous Customer' });
      setSubmitted(true);
      setMessage('');
      setVin('');
      setModel('');
      setMileage('');
      setLanguage('');
      setCategory('');
      setCharCount(0);
      setShowAdvanced(false);
    } else {
      onSubmit(payload);
    }
  }

  const canSubmit = message.trim().length >= 10 && !loading;

  if (mode === 'user' && submitted) {
    return (
      <div className="ticket-form-card">
        <div className="submission-success">
          <div className="success-icon">
            <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#166534" strokeWidth="1.5">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
              <polyline points="22,4 12,14.01 9,11.01"/>
            </svg>
          </div>
          <h2 className="success-title">Request Submitted!</h2>
          <p className="success-sub">Your support request has been received. Our team will review it and get back to you shortly.</p>
          <button className="submit-btn" style={{ marginTop: '16px' }} onClick={() => setSubmitted(false)}>
            Submit Another Request
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="ticket-form-card">
      <div className="card-header">
        <div className="card-header-left">
          <div className="card-icon">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="2">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
            </svg>
          </div>
          <div>
            <h2 className="card-title">
              {mode === 'user' ? 'Submit a Support Request' : 'Customer Message'}
            </h2>
            <p className="card-subtitle">
              {mode === 'user'
                ? 'Describe your issue and we\'ll get back to you with a solution'
                : 'Paste an email or type a customer enquiry below'}
            </p>
          </div>
        </div>
      </div>

      {/* Example messages */}
      <div className="examples-bar">
        <span className="examples-label">Quick examples:</span>
        {EXAMPLE_MESSAGES.map((ex) => (
          <button
            key={ex.label}
            id={`example-${ex.label.replace(/[\s']/g, '-')}`}
            type="button"
            className="example-chip"
            onClick={() => loadExample(ex)}
          >
            {ex.label}
          </button>
        ))}
      </div>

      <form onSubmit={handleSubmit} className="ticket-form">
        {/* Message textarea */}
        <div className="field-group">
          <label className="field-label" htmlFor="customer-message">
            {mode === 'user' ? 'Describe your issue' : 'Customer Message'} <span className="required">*</span>
          </label>
          <div className="textarea-wrapper">
            <textarea
              id="customer-message"
              className="message-textarea"
              placeholder="Describe your vehicle issue in detail… (minimum 10 characters)"
              value={message}
              onChange={handleMessageChange}
              rows={7}
              required
              minLength={10}
            />
            <span className={`char-count ${charCount < 10 && charCount > 0 ? 'char-count--warn' : ''}`}>
              {charCount} chars
            </span>
          </div>
          {charCount > 0 && charCount < 10 && (
            <p className="field-hint field-hint--error">Minimum 10 characters required</p>
          )}
        </div>

        {/* Advanced options toggle */}
        <button
          type="button"
          className="advanced-toggle"
          onClick={() => setShowAdvanced(v => !v)}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ transform: showAdvanced ? 'rotate(180deg)' : 'rotate(0deg)', transition: 'transform 0.2s' }}>
            <polyline points="6,9 12,15 18,9"/>
          </svg>
          {showAdvanced ? 'Hide' : 'Show'} vehicle &amp; settings
        </button>

        {/* Advanced fields */}
        {showAdvanced && (
          <div className="advanced-fields">
            <div className="fields-row">
              <div className="field-group field-group--half">
                <label className="field-label" htmlFor="vin-input">VIN</label>
                <input
                  id="vin-input"
                  className="field-input"
                  type="text"
                  placeholder="e.g. VF3CCHNZ1HE123456"
                  value={vin}
                  onChange={e => setVin(e.target.value)}
                  maxLength={17}
                />
              </div>
              <div className="field-group field-group--half">
                <label className="field-label" htmlFor="model-input">Vehicle Model</label>
                <input
                  id="model-input"
                  className="field-input"
                  type="text"
                  placeholder="e.g. Peugeot 208"
                  value={model}
                  onChange={e => setModel(e.target.value)}
                />
              </div>
            </div>
            <div className="fields-row">
              <div className="field-group field-group--half">
                <label className="field-label" htmlFor="mileage-input">Mileage (km)</label>
                <input
                  id="mileage-input"
                  className="field-input"
                  type="number"
                  placeholder="e.g. 35000"
                  value={mileage}
                  onChange={e => setMileage(e.target.value)}
                  min={0}
                />
              </div>
              <div className="field-group field-group--half">
                <label className="field-label" htmlFor="language-select">Response Language</label>
                <select
                  id="language-select"
                  className="field-input field-select"
                  value={language}
                  onChange={e => setLanguage(e.target.value)}
                >
                  {LANGUAGE_OPTIONS.map(l => (
                    <option key={l.value} value={l.value}>{l.label}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="field-group">
              <label className="field-label" htmlFor="category-select">Category</label>
              <select
                id="category-select"
                className="field-input field-select"
                value={category}
                onChange={e => setCategory(e.target.value)}
              >
                {CATEGORY_OPTIONS.map(c => (
                  <option key={c.value} value={c.value}>{c.label}</option>
                ))}
              </select>
            </div>
          </div>
        )}

        {/* Submit */}
        <button
          id="process-btn"
          type="submit"
          className={`submit-btn ${loading ? 'submit-btn--loading' : ''}`}
          disabled={!canSubmit}
        >
          {loading ? (
            <>
              <span className="spinner" />
              {mode === 'user' ? 'Submitting…' : 'Generating AI response…'}
            </>
          ) : (
            <>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <line x1="22" y1="2" x2="11" y2="13"/>
                <polygon points="22,2 15,22 11,13 2,9"/>
              </svg>
              {mode === 'user' ? 'Submit Request' : 'Process Ticket'}
            </>
          )}
        </button>
      </form>
    </div>
  );
}
