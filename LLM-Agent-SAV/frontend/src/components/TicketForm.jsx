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


const VEHICLE_BRANDS = [
  'Abarth', 'Chrysler', 'Citroën', 'Citroen', 'Dodge', 'DS', 'Fiat', 'Jeep',
  'Lancia', 'Maserati', 'Opel', 'Peugeot', 'Ram', 'Vauxhall'
];
const SORTED_BRANDS = [...VEHICLE_BRANDS].sort((a, b) => b.length - a.length);

function parseMessage(text) {
  const result = { vin: '', model: '', mileage: '', category: '', language: '' };
  if (!text) return result;

  const fr = (text.match(/\b(bonjour|merci|problème|panne|voiture|moteur|batterie|garantie)\b/gi) || []).length;
  const es = (text.match(/\b(hola|gracias|problema|avería|coche|motor|batería)\b/gi) || []).length;
  const it = (text.match(/\b(ciao|grazie|guasto|macchina|motore|batteria)\b/gi) || []).length;
  const de = (text.match(/\b(hallo|danke|problem|fehler|auto|motor|batterie)\b/gi) || []).length;
  const en = (text.match(/\b(hello|hi|thanks|issue|car|engine|battery|started|help)\b/gi) || []).length;

  const max = Math.max(fr, es, it, de, en);
  if (max > 0) {
    if (max === en) result.language = 'en';
    else if (max === fr) result.language = 'fr';
    else if (max === es) result.language = 'es';
    else if (max === it) result.language = 'it';
    else if (max === de) result.language = 'de';
  }

  const lower = text.toLowerCase();
  if (/(warranty|garantie|covered|dealership)/.test(lower)) result.category = 'warranty';
  else if (/(breakdown|start|battery|engine|transmission|not working|error|dashboard)/.test(lower)) result.category = 'breakdown';
  else if (/(service|oil|maintenance|brakes|pad|filter)/.test(lower)) result.category = 'maintenance';
  else if (/(recall|rappel|safety)/.test(lower)) result.category = 'recall';
  else if (/(invoice|billing|facture|pay)/.test(lower)) result.category = 'billing';
  else if (/(navigation|bluetooth|screen|software|app|infotainment)/.test(lower)) result.category = 'software';

  const vinKeyword = text.match(/(?:VIN|vin|Vin)[\s:=\-#]+([A-HJ-NPR-Z0-9]{8,17})/i);
  if (vinKeyword) result.vin = vinKeyword[1].toUpperCase();
  else {
    const vinLoose = text.match(/(?:VIN|vin)[\s:=\-]*([A-Z0-9]{10,17})/i);
    if (vinLoose) result.vin = vinLoose[1].toUpperCase();
    else {
      const bare = text.match(/\b([A-HJ-NPR-Z0-9]{17})\b/i);
      if (bare) result.vin = bare[1].toUpperCase();
    }
  }

  for (const brand of SORTED_BRANDS) {
    const escaped = brand.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const re = new RegExp(`\\b(${escaped}(?:\\s+[A-Za-z0-9]+){0,3})`, 'i');
    const m = text.match(re);
    if (m) {
      let modelStr = m[1].trim();
      const stopWords = ['has', 'have', 'is', 'was', 'the', 'my', 'a', 'an', 'and', 'that', 'which', 'wont', 'avec', 'et', 'qui'];
      const parts = modelStr.split(/\s+/);
      const clean = [];
      for (const p of parts) {
        if (stopWords.includes(p.toLowerCase())) break;
        clean.push(p);
      }
      result.model = clean.join(' ');
      break;
    }
  }

  const mil = text.match(/(\d[\d,\.]+)\s*(km|kilometer|kilometres|miles|mile|mi)\b/i);
  if (mil) result.mileage = String(parseInt(mil[1].replace(/[,\.]/g, ''), 10));

  return result;
}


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
  const [imageFile, setImageFile] = useState(null);
  const [autoFields, setAutoFields] = useState({ vin: false, model: false, mileage: false, language: false, category: false });

  function handleMessageChange(e) {
    const msg = e.target.value;
    setMessage(msg);
    setCharCount(msg.length);

    const parsed = parseMessage(msg);
    if (parsed.vin && (!vin || autoFields.vin)) { setVin(parsed.vin); setAutoFields(f => ({ ...f, vin: true })); }
    if (parsed.model && (!model || autoFields.model)) { setModel(parsed.model); setAutoFields(f => ({ ...f, model: true })); }
    if (parsed.mileage && (!mileage || autoFields.mileage)) { setMileage(parsed.mileage); setAutoFields(f => ({ ...f, mileage: true })); }
    if (parsed.language && (!language || autoFields.language)) { setLanguage(parsed.language); setAutoFields(f => ({ ...f, language: true })); }
    if (parsed.category && (!category || autoFields.category)) { setCategory(parsed.category); setAutoFields(f => ({ ...f, category: true })); }
  }

  function loadExample(ex) {
    setMessage(ex.text);
    setCharCount(ex.text.length);
    const parsed = parseMessage(ex.text);
    setVin(ex.vin || parsed.vin || '');
    setModel(ex.model || parsed.model || '');
    setMileage(ex.mileage || parsed.mileage || '');
    setLanguage(parsed.language || '');
    setCategory(parsed.category || '');
    setAutoFields({
      vin: !ex.vin && !!parsed.vin,
      model: !ex.model && !!parsed.model,
      mileage: !ex.mileage && !!parsed.mileage,
      language: !!parsed.language,
      category: !!parsed.category
    });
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
    if (imageFile) payload.image = imageFile.name;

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
      setImageFile(null);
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
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
              <polyline points="22,4 12,14.01 9,11.01" />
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
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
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

          <div className="attachment-row" style={{ marginTop: '12px', display: 'flex', alignItems: 'center', fontSize: '0.9rem' }}>
            {imageFile ? (
              <div style={{ display: 'flex', alignItems: 'center', color: '#002F6C', fontWeight: '500' }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
                  <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48" />
                </svg>
                <label htmlFor="ticket-image-upload" style={{ cursor: 'pointer', display: 'flex', alignItems: 'center' }}>Change Image <span style={{ margin: '0 8px', color: '#64748b', fontWeight: 'normal' }}>{imageFile.name}</span></label>
                <button type="button" onClick={() => setImageFile(null)} style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', display: 'flex', padding: '2px' }}>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                </button>
              </div>
            ) : (
              <div style={{ display: 'flex', alignItems: 'center', color: '#002F6C', fontWeight: '500' }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ marginRight: '6px' }}>
                  <path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48" />
                </svg>
                <label htmlFor="ticket-image-upload" style={{ cursor: 'pointer' }}>Attach Image</label>
              </div>
            )}
            <input
              id="ticket-image-upload"
              type="file"
              accept="image/*"
              style={{ display: 'none' }}
              onChange={e => {
                if (e.target.files && e.target.files[0]) {
                  setImageFile(e.target.files[0]);
                }
                e.target.value = null;
              }}
            />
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
            <polyline points="6,9 12,15 18,9" />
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
                  onChange={e => { setVin(e.target.value); setAutoFields(af => ({ ...af, vin: false })); }}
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
                  onChange={e => { setModel(e.target.value); setAutoFields(af => ({ ...af, model: false })); }}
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
                  onChange={e => { setMileage(e.target.value); setAutoFields(af => ({ ...af, mileage: false })); }}
                  min={0}
                />
              </div>
              <div className="field-group field-group--half">
                <label className="field-label" htmlFor="language-select">Response Language</label>
                <select
                  id="language-select"
                  className="field-input field-select"
                  value={language}
                  onChange={e => { setLanguage(e.target.value); setAutoFields(af => ({ ...af, language: false })); }}
                >
                  {LANGUAGE_OPTIONS.map(l => (
                    <option key={l.value} value={l.value}>{l.label}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="fields-row">
              <div className="field-group field-group--half">
                <label className="field-label" htmlFor="category-select">Category</label>
                <select
                  id="category-select"
                  className="field-input field-select"
                  value={category}
                  onChange={e => { setCategory(e.target.value); setAutoFields(af => ({ ...af, category: false })); }}
                >
                  {CATEGORY_OPTIONS.map(c => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </div>
              <div className="field-group field-group--half">
                <label className="field-label">Image Detected</label>
                <div className="field-input" style={{ display: 'flex', alignItems: 'center', backgroundColor: '#f8fafc', color: imageFile ? '#166534' : '#64748b', fontWeight: imageFile ? '500' : 'normal' }}>
                  {imageFile ? (
                    <><span style={{ marginRight: '6px' }}>🖼️</span> Yes, image present</>
                  ) : (
                    <><span style={{ marginRight: '6px', opacity: 0.5 }}>🖼️</span> No image</>
                  )}
                </div>
              </div>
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
                <line x1="22" y1="2" x2="11" y2="13" />
                <polygon points="22,2 15,22 11,13 2,9" />
              </svg>
              {mode === 'user' ? 'Submit Request' : 'Process Ticket'}
            </>
          )}
        </button>
      </form>
    </div>
  );
}
