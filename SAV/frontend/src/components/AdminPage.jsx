  import React, { useState, useEffect, useCallback } from 'react';
  import './AdminPage.css';
  import ResultPanel from './ResultPanel';
  import ReportTable from './ReportTable';
  import { UrgencyBadge } from './StatusBadge';
  import { getAllTickets, updateTicket, addTicket, deleteTicket, clearAllTickets } from '../store/tickets';
  import { processTicket, sendReply } from '../api/client';

  const GENERATION_STEPS = [
    { label: "Receiving and parsing email...", icon: "mail", sub: "Inbound Processing" },
    { label: "Extracting text and detecting language...", icon: "translate", sub: "NLP Parser" },
    { label: "Reading attachments and images if present...", icon: "attachment", sub: "OCR Engine" },
    { label: "Understanding context and intent...", icon: "brain", sub: "Semantic Analysis" },
    { label: "Extracting entities and key details...", icon: "database", sub: "Entity Extractor" },
    { label: "Validating business rules...", icon: "shield", sub: "Compliance Check" },
    { label: "Matching similar cases and templates...", icon: "search", sub: "Knowledge Matcher" },
    { label: "Generating final response...", icon: "send", sub: "Response Synthesis" }
  ];

  const StepIcon = ({ name, size = 18 }) => {
    const icons = {
      mail: <><path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" /><polyline points="22,6 12,13 2,6" /></>,
      translate: <><path d="m5 8 6 6" /><path d="m4 14 6-6 2-3" /><path d="M2 5h12" /><path d="M7 2h1" /><path d="m22 22-5-10-5 10" /><path d="M14 18h6" /></>,
      attachment: <path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.59a2 2 0 0 1-2.83-2.83l8.49-8.48" />,
      brain: <><path d="M9.5 2A2.5 2.5 0 0 1 12 4.5v15a2.5 2.5 0 0 1-4.96.44 2.5 2.5 0 0 1-2.96-3.08 3 3 0 0 1-.34-5.58 2.5 2.5 0 0 1 1.32-4.24 2.5 2.5 0 0 1 4.44-2.54Z" /><path d="M14.5 2A2.5 2.5 0 0 0 12 4.5v15a2.5 2.5 0 0 0 4.96.44 2.5 2.5 0 0 0 2.96-3.08 3 3 0 0 0 .34-5.58 2.5 2.5 0 0 0-1.32-4.24 2.5 2.5 0 0 0-4.44-2.54Z" /></>,
      database: <><ellipse cx="12" cy="5" rx="9" ry="3" /><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5" /><path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3" /></>,
      shield: <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />,
      search: <><circle cx="11" cy="11" r="8" /><line x1="21" y1="21" x2="16.65" y2="16.65" /></>,
      send: <><line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" /></>
    };
    return (
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        {icons[name] || <circle cx="12" cy="12" r="10" />}
      </svg>
    );
  };

  function GeneratingSteps() {
    const [stepIndex, setStepIndex] = useState(0);

    useEffect(() => {
      const interval = setInterval(() => {
        setStepIndex(i => Math.min(i + 1, GENERATION_STEPS.length - 1));
      }, 2500);
      return () => clearInterval(interval);
    }, []);

    return (
      <div className="pipeline-container">
        <div className="pipeline-header">
          <div className="pipeline-status">
            <div className="pipeline-spinner-ring"></div>
            <span className="pipeline-title">AI Orchestrator Pipeline</span>
          </div>
          <div className="pipeline-progress">
            Step {stepIndex + 1} of {GENERATION_STEPS.length}
          </div>
        </div>

        <div className="pipeline-timeline">
          {GENERATION_STEPS.map((step, idx) => {
            let statusClass = 'step-pending';
            if (idx < stepIndex) statusClass = 'step-done';
            else if (idx === stepIndex) statusClass = 'step-active';

            return (
              <div key={idx} className={`pipeline-step ${statusClass}`}>
                <div className="step-indicator">
                  <div className="step-dot">
                    {idx < stepIndex && (
                      <svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="4">
                        <polyline points="20 6 9 17 4 12" />
                      </svg>
                    )}
                    {idx === stepIndex && <div className="dot-pulse" />}
                  </div>
                  {idx < GENERATION_STEPS.length - 1 && <div className="step-line" />}
                </div>

                <div className="step-icon-box">
                  <StepIcon name={step.icon} />
                </div>

                <div className="step-content">
                  <div className="step-label">{step.label}</div>
                  <div className="step-sub">{step.sub}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    );
  }

  const LANG_OPTIONS = [
    { value: 'all', label: 'Languages', flag: '' },
    { value: 'en', label: 'English', flag: '🇬🇧' },
    { value: 'fr', label: 'French', flag: '🇫🇷' },
    { value: 'de', label: 'German', flag: '🇩🇪' },
    { value: 'it', label: 'Italian', flag: '🇮🇹' },
    { value: 'es', label: 'Spanish', flag: '🇪🇸' },
    { value: 'pt', label: 'Portuguese', flag: '🇵🇹' },
  ];

  function LangDropdown({ value, onChange }) {
    const [open, setOpen] = useState(false);
    const ref = React.useRef(null);
    const selected = LANG_OPTIONS.find(o => o.value === value) || LANG_OPTIONS[0];

    useEffect(() => {
      const handler = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
      document.addEventListener('mousedown', handler);
      return () => document.removeEventListener('mousedown', handler);
    }, []);

    return (
      <div className="lang-dropdown" ref={ref}>
        <button
          className={`lang-trigger ${open ? 'lang-trigger--open' : ''}`}
          onClick={() => setOpen(o => !o)}
          type="button"
        >
          <span className="lang-flag">{selected.flag}</span>
          <span className="lang-label">{selected.label}</span>
          <svg className="lang-chevron" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <polyline points="6 9 12 15 18 9" />
          </svg>
        </button>
        {open && (
          <div className="lang-menu">
            {LANG_OPTIONS.map(opt => (
              <button
                key={opt.value}
                className={`lang-option ${opt.value === value ? 'lang-option--active' : ''}`}
                onClick={() => { onChange(opt.value); setOpen(false); }}
                type="button"
              >
                <span className="lang-flag">{opt.flag}</span>
                <span className="lang-option-label">{opt.label}</span>
                {opt.value === value && (
                  <svg className="lang-check" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                )}
              </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  function DatePicker({ value, onChange }) {
    const [open, setOpen] = useState(false);
    const [viewDate, setViewDate] = useState(() => value ? new Date(value + 'T00:00:00') : new Date());
    const ref = React.useRef(null);

    useEffect(() => {
      const handler = e => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
      document.addEventListener('mousedown', handler);
      return () => document.removeEventListener('mousedown', handler);
    }, []);

    const formatted = value
      ? new Date(value + 'T00:00:00').toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' })
      : null;

    const year = viewDate.getFullYear();
    const month = viewDate.getMonth();
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const todayStr = new Date().toISOString().split('T')[0];
    const monthName = viewDate.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
    const dayNames = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];

    const prevMonth = () => setViewDate(new Date(year, month - 1, 1));
    const nextMonth = () => setViewDate(new Date(year, month + 1, 1));

    const selectDay = (day) => {
      const d = `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
      onChange(d);
      setOpen(false);
    };

    const cells = [];
    for (let i = 0; i < firstDay; i++) cells.push(<span key={`e${i}`} className="cal-empty" />);
    for (let d = 1; d <= daysInMonth; d++) {
      const dateStr = `${year}-${String(month + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
      const isSelected = dateStr === value;
      const isToday = dateStr === todayStr;
      cells.push(
        <button key={d} type="button"
          className={`cal-day ${isSelected ? 'cal-day--sel' : ''} ${isToday ? 'cal-day--today' : ''}`}
          onClick={() => selectDay(d)}
        >{d}</button>
      );
    }

    return (
      <div className="date-picker-wrapper" ref={ref}>
        <button
          className={`date-trigger ${value ? 'date-trigger--active' : ''}`}
          onClick={() => { setOpen(o => !o); if (value) setViewDate(new Date(value + 'T00:00:00')); }}
          type="button"
        >
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <rect x="3" y="4" width="18" height="18" rx="2" ry="2" />
            <line x1="16" y1="2" x2="16" y2="6" />
            <line x1="8" y1="2" x2="8" y2="6" />
            <line x1="3" y1="10" x2="21" y2="10" />
          </svg>
          <span>{formatted || 'Pick a date'}</span>
          {value && (
            <span className="date-clear" onClick={e => { e.stopPropagation(); onChange(''); }}>
              <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3">
                <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </span>
          )}
        </button>
        {open && (
          <div className="cal-popup">
            <div className="cal-header">
              <button type="button" className="cal-nav" onClick={prevMonth}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><polyline points="15 18 9 12 15 6" /></svg>
              </button>
              <span className="cal-month">{monthName}</span>
              <button type="button" className="cal-nav" onClick={nextMonth}>
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><polyline points="9 6 15 12 9 18" /></svg>
              </button>
            </div>
            <div className="cal-days-header">
              {dayNames.map(d => <span key={d} className="cal-dname">{d}</span>)}
            </div>
            <div className="cal-grid">{cells}</div>
            <div className="cal-footer">
              <button type="button" className="cal-footer-btn" onClick={() => { onChange(''); setOpen(false); }}>Clear</button>
              <button type="button" className="cal-footer-btn cal-footer-btn--today" onClick={() => { onChange(todayStr); setOpen(false); }}>Today</button>
            </div>
          </div>
        )}
      </div>
    );
  }

  function timeAgo(isoString) {
    if (!isoString) return 'just now';
    const now = new Date();
    const past = new Date(isoString);
    let diff = Math.floor((now - past) / 1000);
    
    if (isNaN(diff)) return 'just now';
    if (diff < 0) diff = 0; // Handle clock skew or local-vs-utc if browser is off
    if (diff < 60) return `Just now`;
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return `${Math.floor(diff / 86400)}d ago`;
  }

  const VEHICLE_BRANDS = [
    'Toyota', 'Volkswagen', 'Ford', 'Honda', 'Hyundai', 'Nissan', 'Chevrolet', 'Kia',
    'Mercedes-Benz', 'BMW', 'Audi', 'Tesla', 'Renault', 'Peugeot', 'Fiat', 'Jeep',
    'Dacia', 'Mazda', 'Volvo', 'Skoda', 'SEAT', 'Porsche', 'Ferrari',
  ];

  // Sorted longest-first
  const SORTED_BRANDS = [...VEHICLE_BRANDS].sort((a, b) => b.length - a.length);

  function parseMessage(text) {
    const result = { vin: '', model: '', mileage: '', customerName: '' };
    if (!text) return result;

    // ── Customer Name: "my name is X", "I'm X", "je m'appel(le) X", "je suis X", etc. ──
    // Capture 1-2 words max (first name + optional last name) and stop at conjunctions
    const nameMatch = text.match(
      /(?:my name is|i(?:'|')m called|i(?:'|')m|i am|je m(?:'|')appel(?:le)?|je suis|mon nom(?:\s+est|\s*:)|nom(?::\s*|\s+est\s+)|c(?:'|')est|name[:\s]+)\s+([A-ZÀ-Ÿa-zà-ÿ][a-zà-ÿÀ-ÖØ-öø-ÿ]+(?:\s+[A-ZÀ-Ÿa-zà-ÿ][a-zà-ÿÀ-ÖØ-öø-ÿ]+)?)/i
    );
    if (nameMatch) {
      // Reject if the captured name starts with a known non-name word
      const stopStarts = ['un', 'une', 'le', 'la', 'de', 'du', 'des', 'et', 'au', 'avec', 'j', 'je', 'il', 'elle', 'mon', 'ma', 'car', 'the', 'a', 'an'];
      const words = nameMatch[1].trim().split(/\s+/);
      // Drop trailing words that are conjunctions / stop-words
      const nameStops = new Set(['et', 'and', 'avec', 'j', 'je', 'qu', 'que', 'qui', 'mais', 'ou', 'car', 'ni', 'donc', 'or']);
      while (words.length > 1 && nameStops.has(words[words.length - 1].toLowerCase())) {
        words.pop();
      }
      const firstWord = words[0].toLowerCase().replace(/[^a-zà-ÿ]/g, '');
      if (!stopStarts.includes(firstWord)) {
        result.customerName = words
          .map(w => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
          .join(' ');
      }
    }

    // ── VIN: keyword-prefixed first, then bare 17-char alphanum ──
    const vinKeyword = text.match(/(?:VIN|vin|Vin)[\s:=\-#]+([A-HJ-NPR-Z0-9]{8,17})/i);
    if (vinKeyword) {
      result.vin = vinKeyword[1].toUpperCase();
    } else {
      // also catch sequences like "= EZ123456789006732" (user used regular letters)
      const vinLoose = text.match(/(?:VIN|vin)[\s:=\-#]*([A-Z0-9]{10,17})/i);
      if (vinLoose) result.vin = vinLoose[1].toUpperCase();
    }
    // Fallback: any 17-char alphanumeric token (standalone word)
    if (!result.vin) {
      const bare = text.match(/\b([A-HJ-NPR-Z0-9]{17})\b/i);
      if (bare) result.vin = bare[1].toUpperCase();
    }
    // - [x] Fix date serialization in `backend/app/api/endpoints.py`
    // - [x] Update `timeAgo` helper in `frontend/src/components/AdminPage.jsx` for robustness
    // - [x] Verify date filtering in the Admin Panel
    // - [x] Perform final manual check of the UI

    // ── Model: brand + optional model/trim (up to 3 words after brand) ──
    for (const brand of SORTED_BRANDS) {
      const escaped = brand.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      const re = new RegExp(`\\b(${escaped}(?:\\s+[A-Za-z0-9]+){0,3})`, 'i');
      const m = text.match(re);
      if (m) {
        let modelStr = m[1].trim();
        const stopWords = ['has', 'have', 'is', 'was', 'the', 'my', 'a', 'an', 'and', 'that', 'which', 'with', 'shows', 'does', 'wont', 'avec', 'et', 'de', 'du', 'des', 'au', 'en', 'qui', 'que'];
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

    // ── Mileage: number + km / miles / mi ──
    const mil = text.match(/(\d[\d,\.]+)\s*(km|kilometer|kilometres|miles|mile|mi)\b/i);
    if (mil) {
      result.mileage = String(parseInt(mil[1].replace(/[,\.]/g, ''), 10));
    }

    return result;
  }

  // ─── Create / Edit Modal ──────────────────────────────────────────────────────
  function TicketModal({ initial, onSave, onClose }) {
    const isEdit = !!initial;

    // Track which fields were auto-extracted vs manually typed
    const [autoFields, setAutoFields] = useState({ customerName: false, vin: false, model: false, mileage: false });

    const [form, setForm] = useState({
      customerName: initial?.customerName || '',
      customer_message: initial?.customer_message || '',
      vin: initial?.vin || '',
      model: initial?.model || '',
      mileage: initial?.mileage ? String(initial.mileage) : '',
    });

    // On mount: parse the message and auto-fill empty fields
    useEffect(() => {
      const msg = initial?.customer_message;
      if (!msg) return;
      const parsed = parseMessage(msg);
      const af = { customerName: false, vin: false, model: false, mileage: false };
      setForm(f => {
        const next = { ...f };
        const isAnon = !f.customerName || f.customerName === 'Anonymous Customer';
        if (isAnon && parsed.customerName) { next.customerName = parsed.customerName; af.customerName = true; }
        if (!f.vin && parsed.vin) { next.vin = parsed.vin; af.vin = true; }
        if (!f.model && parsed.model) { next.model = parsed.model; af.model = true; }
        if (!f.mileage && parsed.mileage) { next.mileage = parsed.mileage; af.mileage = true; }
        return next;
      });
      setAutoFields(af);
    }, []); // eslint-disable-line react-hooks/exhaustive-deps

    function handleMessageChange(e) {
      const msg = e.target.value;
      const parsed = parseMessage(msg);
      setForm(f => {
        const next = { ...f, customer_message: msg };
        const af = { ...autoFields };
        // Auto-fill if field is empty/anon or was previously auto-filled
        const isAnon = !f.customerName || f.customerName === 'Anonymous Customer';
        if (parsed.customerName && (isAnon || autoFields.customerName)) { next.customerName = parsed.customerName; af.customerName = true; }
        else if (!parsed.customerName && autoFields.customerName) { next.customerName = ''; af.customerName = false; }
        if (parsed.vin && (!f.vin || autoFields.vin)) { next.vin = parsed.vin; af.vin = true; }
        else if (!parsed.vin && autoFields.vin) { next.vin = ''; af.vin = false; }
        if (parsed.model && (!f.model || autoFields.model)) { next.model = parsed.model; af.model = true; }
        else if (!parsed.model && autoFields.model) { next.model = ''; af.model = false; }
        if (parsed.mileage && (!f.mileage || autoFields.mileage)) { next.mileage = parsed.mileage; af.mileage = true; }
        else if (!parsed.mileage && autoFields.mileage) { next.mileage = ''; af.mileage = false; }
        setAutoFields(af);
        return next;
      });
    }

    function setManual(field, value) {
      setAutoFields(af => ({ ...af, [field]: false }));
      setForm(f => ({ ...f, [field]: value }));
    }

    function handleSave(e) {
      e.preventDefault();
      if (!form.customer_message.trim() || form.customer_message.trim().length < 10) return;
      onSave({
        ...form,
        mileage: form.mileage ? parseInt(form.mileage, 10) : undefined,
      });
    }

    return (
      <div className="modal-backdrop" onClick={onClose}>
        <div className="modal-box" onClick={e => e.stopPropagation()}>
          <div className="modal-header">
            <span className="modal-title">{isEdit ? 'Edit Ticket' : 'New Ticket'}</span>
            <button className="modal-close" onClick={onClose}>✕</button>
          </div>
          <form onSubmit={handleSave} className="modal-form">
            <div className="modal-row">
              <label className="modal-label">
                Customer Name {autoFields.customerName && <span className="auto-chip">auto</span>}
              </label>
              <input className="modal-input" value={form.customerName} onChange={e => setManual('customerName', e.target.value)} placeholder="e.g. Jean Dupont" />
            </div>
            <div className="modal-row">
              <label className="modal-label">
                Message <span className="req">*</span>
                <span className="modal-hint">— VIN, model &amp; mileage auto-detected</span>
              </label>
              <textarea className="modal-textarea" value={form.customer_message} onChange={handleMessageChange} rows={4} placeholder="Minimum 10 characters…" required minLength={10} />
            </div>
            <div className="modal-grid">
              <div className="modal-row">
                <label className="modal-label">
                  VIN {autoFields.vin && <span className="auto-chip">auto</span>}
                </label>
                <input className="modal-input" value={form.vin} onChange={e => setManual('vin', e.target.value)} placeholder="17-char VIN" maxLength={20} />
              </div>
              <div className="modal-row">
                <label className="modal-label">
                  Model {autoFields.model && <span className="auto-chip">auto</span>}
                </label>
                <input className="modal-input" value={form.model} onChange={e => setManual('model', e.target.value)} placeholder="e.g. Peugeot 208" />
              </div>
            </div>
            <div className="modal-row">
              <label className="modal-label">
                Mileage (km) {autoFields.mileage && <span className="auto-chip">auto</span>}
              </label>
              <input className="modal-input" type="number" value={form.mileage} onChange={e => setManual('mileage', e.target.value)} placeholder="e.g. 35000" min={0} />
            </div>
            <div className="modal-actions">
              <button type="button" className="crud-btn crud-btn--ghost" onClick={onClose}>Cancel</button>
              <button type="submit" className="crud-btn crud-btn--primary">{isEdit ? 'Save Changes' : 'Create Ticket'}</button>
            </div>
          </form>
        </div>
      </div>
    );
  }

  // ─── Confirm delete dialog ────────────────────────────────────────────────────
  function ConfirmModal({ message, onConfirm, onClose }) {
    return (
      <div className="modal-backdrop" onClick={onClose}>
        <div className="modal-box modal-box--confirm" onClick={e => e.stopPropagation()}>
          {/* Warning icon */}
          <div className="confirm-icon-wrapper">
            <div className="confirm-icon-circle">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#dc2626" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="3,6 5,6 21,6" />
                <path d="M19,6v14a2,2,0,0,1-2,2H7a2,2,0,0,1-2-2V6m3,0V4a2,2,0,0,1,2-2h4a2,2,0,0,1,2,2v2" />
                <line x1="10" y1="11" x2="10" y2="17" />
                <line x1="14" y1="11" x2="14" y2="17" />
              </svg>
            </div>
          </div>
          {/* Content */}
          <div className="confirm-content">
            <h3 className="confirm-title">Delete Ticket</h3>
            <p className="confirm-msg">{message}</p>
          </div>
          {/* Actions */}
          <div className="confirm-actions">
            <button className="confirm-btn confirm-btn--cancel" onClick={onClose}>
              Cancel
            </button>
            <button className="confirm-btn confirm-btn--delete" onClick={onConfirm}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <polyline points="3,6 5,6 21,6" />
                <path d="M19,6v14a2,2,0,0,1-2,2H7a2,2,0,0,1-2-2V6m3,0V4a2,2,0,0,1,2-2h4a2,2,0,0,1,2,2v2" />
              </svg>
              Delete
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ─── Main AdminPage ───────────────────────────────────────────────────────────
  export default function AdminPage({ onViewAnalytics }) {
    const [tickets, setTickets] = useState(() => {
    // Initial populate from store's cache
    return JSON.parse(localStorage.getItem('sav_cached_tickets') || '[]');
  });
    const [selectedId, setSelectedId] = useState(null);
    const [generatingId, setGeneratingId] = useState(null);
    const [filter, setFilter] = useState('all');
    const [dateFilter, setDateFilter] = useState(''); // YYYY-MM-DD
    const [langFilter, setLangFilter] = useState('all');
    const [showCreate, setShowCreate] = useState(false);
    const [editTicket, setEditTicket] = useState(null);   // ticket to edit
    const [deleteId, setDeleteId] = useState(null);       // ticket id to confirm-delete
    const [exportFromDate, setExportFromDate] = useState(''); // Export date range start
    const [exportToDate, setExportToDate] = useState('');   // Export date range end
    const [exportScope, setExportScope] = useState('all');
    const [isExporting, setIsExporting] = useState(false);  // Export loading state
    const [viewMode, setViewMode] = useState('inbox'); // 'inbox' or 'table'

    const loadTickets = useCallback(async () => {
      try {
        const all = await getAllTickets(dateFilter);
        setTickets(all);
      } catch (err) {
        console.error("Failed to load tickets:", err);
      }
    }, [dateFilter]);

    // Initial load
    useEffect(() => {
      loadTickets();
    }, [loadTickets]);

    // Polling logic
    const modalOpen = !!deleteId || !!showCreate || !!editTicket;
    useEffect(() => {
      if (modalOpen) return;
      const interval = setInterval(loadTickets, 3000);
      return () => clearInterval(interval);
    }, [loadTickets, modalOpen]);

    const selectedTicket = tickets.find(t => t.id === selectedId);

    const filteredTickets = tickets.filter(t => {
      if (filter === 'pending' && t.status !== 'pending') return false;
      if (filter === 'processed' && t.status !== 'processed') return false;
      
      if (langFilter !== 'all') {
        const aiLang = t.aiResult?.detected_language?.slice(0, 2)?.toLowerCase();
        const storedLang = t.language?.toLowerCase();
        const msg = (t.customer_message || '').toLowerCase();
        const heuristicLang = (() => {
          if (/\b(bonjour|merci|voiture|phare|code|tableau|bord|kilom)\b/.test(msg)) return 'fr';
          if (/\b(buongiorno|grazie|auto|mattina|faro|errore|tagliando|aria)\b/.test(msg)) return 'it';
          if (/\b(guten|morgen|danke|auto|fahrzeug|fehler|kilometer|bitte)\b/.test(msg)) return 'de';
          if (/\b(buenos|gracias|coche|mañana|faro|error|kilómetros|hola)\b/.test(msg)) return 'es';
          if (/\b(obrigado|carro|manhã|farol|erro|quilómetros|bom)\b/.test(msg)) return 'pt';
          if (/\b(hello|morning|battery|headlight|dashboard|mileage|please|won't|start)\b/.test(msg)) return 'en';
          return null;
        })();
        if ((aiLang || heuristicLang || storedLang) !== langFilter) return false;
      }
      return true;
    });

    const handleCreate = async (data) => {
      addTicket(data);
      await loadTickets();
      setShowCreate(false);
    };

    const handleEdit = async (data) => {
      const msgChanged = data.customer_message !== editTicket.customer_message;
      await updateTicket(editTicket.id, { 
        ...data, 
        status: msgChanged ? 'pending' : editTicket.status, 
        aiResult: msgChanged ? null : editTicket.aiResult 
      });
      await loadTickets();
      setEditTicket(null);
    };

    const handleDelete = async () => {
      if (!deleteId) return;
      try {
        await deleteTicket(deleteId);
        // Optimistic UI update or reload
        setTickets(prev => prev.filter(t => t.id !== deleteId));
        if (selectedId === deleteId) setSelectedId(null);
        setDeleteId(null);
        await loadTickets(); // Sync with backend
      } catch (err) {
        console.error("Delete failed:", err);
        alert("Failed to delete ticket. Please try again.");
        setDeleteId(null);
      }
    };

    const handleClearAll = async () => {
      try {
        await clearAllTickets();
        setTickets([]);
        setSelectedId(null);
        await loadTickets(); // Verify it's actually empty
      } catch (err) {
        console.error("Clear all failed:", err);
        alert("Failed to clear tickets. Please try again.");
      }
    };

    const handleExport = async () => {
      if (exportScope === 'current' && !selectedTicket) {
        alert('Please select a ticket before exporting the current incident.');
        return;
      }

      setIsExporting(true);
      try {
        const params = new URLSearchParams();
        if (exportFromDate) params.append('date_from', exportFromDate);
        if (exportToDate) params.append('date_to', exportToDate);
        params.append('scope', exportScope);
        if (exportScope === 'current' && selectedTicket && !selectedTicket.id.startsWith('local-')) {
          params.append('ticket_id', selectedTicket.id);
        }

        const queryString = params.toString();
        const url = `/api/v1/export/emails${queryString ? '?' + queryString : ''}`;
        
        const response = await fetch(url);
        if (!response.ok) {
          const body = await response.text();
          throw new Error(`Export failed: ${response.statusText} ${body}`);
        }
        
        const blob = await response.blob();
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = downloadUrl;
        a.download = `email_tickets_export_${new Date().toISOString().split('T')[0]}.xlsx`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(downloadUrl);

        setExportFromDate('');
        setExportToDate('');
      } catch (err) {
        console.error("Export failed:", err);
        alert(`Export failed. Please try again. ${err.message || ''}`);
      } finally {
        setIsExporting(false);
      }
    };

    const handleGenerateResponse = async (ticket) => {
      setGeneratingId(ticket.id);
      try {
        const payload = { 
          customer_message: ticket.customer_message, 
          vin: ticket.vin || undefined, 
          model: ticket.model || undefined, 
          mileage: ticket.mileage ? parseInt(ticket.mileage, 10) : undefined 
        };
        const result = await processTicket(payload);
        const detectedLang = result.detected_language || 'en';
        await updateTicket(ticket.id, {
          status: 'processed',
          aiResult: result,
          language: detectedLang
        });
        await loadTickets();
      } catch (err) {
        const errorMsg = err?.response?.data?.detail || err?.message || 'API error';
        await updateTicket(ticket.id, { status: 'error', errorMsg });
        await loadTickets();
      } finally {
        setGeneratingId(null);
      }
    };

    const [sendingReply, setSendingReply] = useState(false);
    const [replySent, setReplySent] = useState(null); // null | 'ok' | 'error'

    const handleSendReply = async (ticket) => {
      // response_draft is a GeneratedReply object: { response_text, mode, evidence_summary }
      const draft = ticket?.aiResult?.response_draft?.response_text || ticket?.aiResult?.response_draft;
      if (!draft || typeof draft !== 'string') { setReplySent('error'); return; }
      const rawSender = ticket.customerName || '';
      const emailMatch = rawSender.match(/<([^>]+)>/) || rawSender.match(/(\S+@\S+)/);
      const toEmail = emailMatch ? emailMatch[1] : rawSender.trim();
      if (!toEmail || !toEmail.includes('@')) { setReplySent('error'); return; }
      setSendingReply(true);
      setReplySent(null);
      try {
        const subject = ticket.subject ? `Re: ${ticket.subject}` : `Re: Your SAV support request`;
        await sendReply({ to_email: toEmail, subject, body: draft });
        setReplySent('ok');
        await updateTicket(ticket.id, { replySentAt: new Date().toISOString() });
      } catch (err) {
        console.error('Send reply error:', err);
        setReplySent('error');
      } finally {
        setSendingReply(false);
      }
    };

    const pendingCount = tickets.filter(t => t.status === 'pending').length;

    return (
      <div className="admin-page">
        {/* Modals */}
        {showCreate && <TicketModal onSave={handleCreate} onClose={() => setShowCreate(false)} />}
        {editTicket && <TicketModal initial={editTicket} onSave={handleEdit} onClose={() => setEditTicket(null)} />}

        {deleteId && (
          <ConfirmModal
            message="Delete this ticket? This cannot be undone."
            onConfirm={handleDelete}
            onClose={() => setDeleteId(null)}
          />
        )}

        {/* Admin header strip - compact 2-row layout */}
        <div className="admin-strip">
          <div className="admin-strip-inner">
            {/* Row 1: Title and Filters */}
            <div className="admin-strip-row">
              <div className="admin-strip-left">
                <div className="admin-badge">
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                  </svg>
                  Admin Panel
                </div>
                <h2 className="admin-strip-title">Email Inbox &amp; Response Generation</h2>
              </div>
              
              {/* Filters on the right of title */}
              <div className="admin-filters-bar">
                <div className="filter-group">
                  <label>DATE:</label>
                  <DatePicker value={dateFilter} onChange={setDateFilter} />
                </div>
                <div className="filter-group">
                  <label>LANG:</label>
                  <LangDropdown value={langFilter} onChange={setLangFilter} />
                </div>

                <div className="view-toggle-group">
                  <button 
                    className={`view-toggle-btn ${viewMode === 'inbox' ? 'active' : ''}`}
                    onClick={() => setViewMode('inbox')}
                  >
                    Inbox
                  </button>
                  <button 
                    className={`view-toggle-btn ${viewMode === 'table' ? 'active' : ''}`}
                    onClick={() => setViewMode('table')}
                  >
                    Reports
                  </button>
                </div>
                {(dateFilter || langFilter !== 'all') && (
                  <button
                    className="reset-filters-btn"
                    onClick={() => { setDateFilter(''); setLangFilter('all'); }}
                    title="Clear filters"
                  >
                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
                      <line x1="18" y1="6" x2="6" y2="18" /><line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                  </button>
                )}
              </div>
            </div>

            {/* Row 2: Export and Action controls */}
            <div className="admin-strip-row">
              {/* Export section */}
              <div className="admin-export-bar">
                <div className="export-group">
                  <label>EXPORT</label>
                  <DatePicker value={exportFromDate} onChange={setExportFromDate} />
                </div>
                <div className="export-group">
                  <label>TO</label>
                  <DatePicker value={exportToDate} onChange={setExportToDate} />
                </div>
                <div className="export-group export-scope-group">
                  <label>SCOPE</label>
                  <div className="export-scope-options">
                    <button
                      type="button"
                      className={`scope-btn ${exportScope === 'all' ? 'scope-btn--active' : ''}`}
                      onClick={() => setExportScope('all')}
                      disabled={isExporting}
                    >
                      All
                    </button>
                    <button
                      type="button"
                      className={`scope-btn ${exportScope === 'current' ? 'scope-btn--active' : ''}`}
                      onClick={() => setExportScope('current')}
                      disabled={isExporting}
                    >
                      Current
                    </button>
                  </div>
                </div>
                <button 
                  className="crud-btn crud-btn--success crud-btn--sm" 
                  onClick={handleExport}
                  disabled={isExporting || (exportScope === 'current' && (!selectedTicket || selectedTicket.id.startsWith('local-')))}
                  title="Export selected emails"
                >
                  {isExporting ? (
                    <>
                      <span className="mini-spinner" />
                      Exporting...
                    </>
                  ) : (
                    <>
                      <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                        <polyline points="7 10 12 15 17 10" />
                        <line x1="12" y1="15" x2="12" y2="3" />
                      </svg>
                      Export
                    </>
                  )}
                </button>
              </div>

              {/* Action controls */}
              <div className="admin-controls-group">
                <button id="create-ticket-btn" className="crud-btn crud-btn--primary crud-btn--sm" onClick={() => setShowCreate(true)} title="Create new ticket">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5"><line x1="12" y1="5" x2="12" y2="19" /><line x1="5" y1="12" x2="19" y2="12" /></svg>
                  New
                </button>
                {pendingCount > 0 && <span className="pending-count-badge">{pendingCount} pending</span>}
                <button className="clear-btn" onClick={() => { if (window.confirm('Clear all tickets? This cannot be undone.')) handleClearAll(); }} title="Delete all tickets">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <polyline points="3,6 5,6 21,6" /><path d="M19,6v14a2,2,0,0,1-2,2H7a2,2,0,0,1-2-2V6m3,0V4a2,2,0,0,1,2-2h4a2,2,0,0,1,2,2v2" />
                  </svg>
                  Clear
                </button>
                <button className="refresh-btn" onClick={loadTickets} title="Refresh ticket list">
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <polyline points="23,4 23,10 17,10" /><polyline points="1,20 1,14 7,14" />
                    <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15" />
                  </svg>
                  Refresh
                </button>
                <button 
                  className="analytics-btn" 
                  onClick={onViewAnalytics}
                  title="View performance analytics"
                >
                  <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                    <line x1="12" y1="2" x2="12" y2="22" />
                    <path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6" />
                  </svg>
                  Analytics
                </button>
              </div>
            </div>

            {/* Export warning message */}
            {exportScope === 'current' && (!selectedTicket || selectedTicket.id.startsWith('local-')) && (
              <div className="export-warning">
                ℹ️ Select an existing saved ticket to export the current incident.
              </div>
            )}
          </div>
        </div>

        <div className="admin-body">
          {viewMode === 'inbox' ? (
            <>
              {/* Left: inbox list */}
              <div className="inbox-col">
            {/* Filter tabs */}
            <div className="inbox-filters">
              {['all', 'pending', 'processed'].map(f => (
                <button
                  key={f}
                  className={`filter-btn ${filter === f ? 'filter-btn--active' : ''}`}
                  onClick={() => setFilter(f)}
                >
                  {f.charAt(0).toUpperCase() + f.slice(1)}
                  {f === 'pending' && pendingCount > 0 && (
                    <span className="filter-count">{pendingCount}</span>
                  )}
                </button>
              ))}
            </div>

            {/* Inbox items */}
            <div className="inbox-list">
              {filteredTickets.length === 0 ? (
                <div className="inbox-empty">
                  <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
                    <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                    <polyline points="22,6 12,13 2,6" />
                  </svg>
                  <p>No {filter !== 'all' ? filter : ''} tickets</p>
                </div>
              ) : filteredTickets.map(ticket => (
                <div
                  key={ticket.id}
                  id={`ticket-${ticket.id}`}
                  className={`inbox-item ${selectedId === ticket.id ? 'inbox-item--selected' : ''} ${ticket.status === 'processed' ? 'inbox-item--done' : ''}`}
                  onClick={() => setSelectedId(ticket.id)}
                >
                  <div className="inbox-item-header">
                    <span className="inbox-sender">
                      <span className="sender-avatar">
                        {(ticket.customerName || 'A').charAt(0).toUpperCase()}
                      </span>
                      {ticket.customerName || 'Anonymous Customer'}
                    </span>
                    <span className="inbox-time">{timeAgo(ticket.submittedAt)}</span>
                  </div>
                  <p className="inbox-model">{ticket.model || 'Unknown Vehicle'} {ticket.vin ? `· ${ticket.vin.slice(0, 8)}…` : ''}</p>
                  <p className="inbox-preview">{ticket.customer_message.slice(0, 100)}…</p>
                  <div className="inbox-item-footer">
                    <span className={`status-tag status-tag--${ticket.status}`}>
                      {ticket.status === 'pending' ? '● Pending' : ticket.status === 'processed' ? '✓ Processed' : '⚠ Error'}
                    </span>
                    {/* CRUD row */}
                    <div className="item-crud-row">
                      {ticket.status === 'pending' && generatingId !== ticket.id && (
                        <button
                          className="crud-btn crud-btn--xs crud-btn--primary"
                          title="Generate AI response"
                          onClick={e => { e.stopPropagation(); setSelectedId(ticket.id); handleGenerateResponse(ticket); }}
                        >
                          Generate →
                        </button>
                      )}
                      {generatingId === ticket.id && (
                        <span className="generating-spin"><span className="mini-spinner" /></span>
                      )}
                      <button
                        className="crud-btn crud-btn--xs crud-btn--outline"
                        title="Edit ticket"
                        onClick={e => { e.stopPropagation(); setEditTicket(ticket); }}
                      >
                        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" /><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" /></svg>
                      </button>
                      <button
                        className="crud-btn crud-btn--xs crud-btn--danger-ghost"
                        title="Delete ticket"
                        onClick={e => { e.stopPropagation(); setDeleteId(ticket.id); }}
                      >
                        <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2"><polyline points="3,6 5,6 21,6" /><path d="M19,6v14a2,2,0,0,1-2,2H7a2,2,0,0,1-2-2V6m3,0V4a2,2,0,0,1,2-2h4a2,2,0,0,1,2,2v2" /></svg>
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Right: detail panel */}
          <div className="detail-col">
            {!selectedTicket ? (
              <div className="detail-empty">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="#d1d5db" strokeWidth="1.5">
                  <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                  <polyline points="22,6 12,13 2,6" />
                </svg>
                <p className="detail-empty-title">Select an email</p>
                <p className="detail-empty-sub">Click a ticket on the left to view the message and generate an AI response.</p>
              </div>
            ) : (
              <div className="detail-panel">
                {/* Email header with inline Edit / Delete */}
                <div className="email-header">
                  <div className="email-from">
                    <div className="email-avatar">
                      {(selectedTicket.customerName || 'A').charAt(0).toUpperCase()}
                    </div>
                    <div>
                      <div className="email-from-name">{selectedTicket.customerName || 'Anonymous Customer'}</div>
                      <div className="email-from-time">Submitted {timeAgo(selectedTicket.submittedAt)}</div>
                    </div>
                  </div>
                  <div className="email-header-right">
                    <div className="email-meta-tags">
                      {selectedTicket.model && <span className="meta-tag">{selectedTicket.model}</span>}
                      {selectedTicket.vin && <span className="meta-tag meta-tag--mono">{selectedTicket.vin}</span>}
                      {selectedTicket.mileage && <span className="meta-tag">{selectedTicket.mileage.toLocaleString()} km</span>}
                    </div>
                    <div className="detail-crud-row">
                      <button id="edit-ticket-btn" className="crud-btn crud-btn--outline crud-btn--sm" onClick={() => setEditTicket(selectedTicket)}>
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7" /><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z" /></svg>
                        Edit
                      </button>
                      <button id="delete-ticket-btn" className="crud-btn crud-btn--danger crud-btn--sm" onClick={() => setDeleteId(selectedTicket.id)}>
                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="3,6 5,6 21,6" /><path d="M19,6v14a2,2,0,0,1-2,2H7a2,2,0,0,1-2-2V6m3,0V4a2,2,0,0,1,2-2h4a2,2,0,0,1,2,2v2" /></svg>
                        Delete
                      </button>
                    </div>
                  </div>
                </div>

                {/* Email body */}
                <div className="email-body">
                  {selectedTicket.subject && (
                    <div className="email-subject-line">
                      <span className="subject-label">Subject:</span> {selectedTicket.subject}
                    </div>
                  )}
                  <div className="message-content">
                    {selectedTicket.customer_message.split('\n').map((line, i) => (
                      <p key={i}>{line || <br />}</p>
                    ))}
                  </div>

                  {/* Attachment Images */}
                  {selectedTicket.attachments && selectedTicket.attachments.length > 0 && (
                    <div className="email-attachments-gallery">
                      {selectedTicket.attachments.map((att, idx) => {
                        const isImage = (att.mime_type && att.mime_type.startsWith('image/')) || 
                                        (att.filename && /\.(jpg|jpeg|png|gif|webp)$/i.test(att.filename));
                        if (!isImage && !att.data?.startsWith('data:image')) return null;
                        
                        return (
                          <div key={idx} className="attachment-item">
                            <img 
                              src={att.data || `http://localhost:8000${att.path || att.url || ''}`} 
                              alt={att.filename || 'Attachment'} 
                              className="attachment-img"
                              onClick={() => window.open(att.data || `http://localhost:8000${att.path || att.url || ''}`, '_blank')}
                            />
                            <div className="attachment-name">{att.filename}</div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                {/* Generate button or result */}
                {generatingId === selectedTicket.id ? (
                  <div className="generate-action">
                    <GeneratingSteps />
                  </div>
                ) : selectedTicket.status === 'pending' ? (
                  <div className="generate-action">
                    <button
                      id="generate-response-btn"
                      className="generate-btn"
                      onClick={() => handleGenerateResponse(selectedTicket)}
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                        <circle cx="12" cy="12" r="3" />
                        <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
                      </svg>
                      Generate AI Response
                    </button>
                    <p className="generate-hint">The AI will analyse this message, search the knowledge base, and draft a personalised reply.</p>
                  </div>
                ) : selectedTicket.status === 'error' ? (
                  <div className="error-bar">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#b91c1c" strokeWidth="2">
                      <circle cx="12" cy="12" r="10" /><line x1="12" y1="8" x2="12" y2="12" /><line x1="12" y1="16" x2="12.01" y2="16" />
                    </svg>
                    {selectedTicket.errorMsg || 'Generation failed. Is the backend running?'}
                    <button className="retry-btn" onClick={() => handleGenerateResponse(selectedTicket)}>Retry</button>
                  </div>
                ) : selectedTicket.status === 'processed' && selectedTicket.aiResult ? (
                  <div className="ai-result-section">
                    <div className="ai-result-label">
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#0d9488" strokeWidth="2">
                        <circle cx="12" cy="12" r="3" />
                        <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
                      </svg>
                      AI Response Generated
                    </div>
                    <ResultPanel
                      result={selectedTicket.aiResult}
                      error={null}
                      onRegenerate={() => handleGenerateResponse(selectedTicket)}
                    />
                  </div>
                ) : null}

                {/* ── Send Reply Button shown once AI result is available ── */}
                {selectedTicket.status === 'processed' && (selectedTicket.aiResult?.response_draft?.response_text || typeof selectedTicket.aiResult?.response_draft === 'string') && (
                  <div style={{ marginTop: '12px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <button
                      id="send-reply-btn"
                      className="generate-btn"
                      style={{ background: sendingReply ? '#64748b' : replySent === 'ok' ? '#047857' : '#1d4ed8', cursor: sendingReply ? 'wait' : 'pointer' }}
                      onClick={() => { setReplySent(null); handleSendReply(selectedTicket); }}
                      disabled={sendingReply}
                    >
                      {sendingReply ? (
                        <>
                          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" style={{ animation: 'spin 1s linear infinite' }}>
                            <path d="M21 12a9 9 0 1 1-6.219-8.56" />
                          </svg>
                          Envoi en cours…
                        </>
                      ) : replySent === 'ok' ? (
                        <>
                          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><polyline points="20 6 9 17 4 12" /></svg>
                          Réponse envoyée ✓
                        </>
                      ) : (
                        <>
                          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                            <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
                          </svg>
                          Envoyer par email au client
                        </>
                      )}
                    </button>
                    {replySent === 'error' && (
                      <span style={{ color: '#b91c1c', fontSize: '13px' }}>⚠ Échec de l'envoi. Vérifiez les credentials SMTP.</span>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
          </>
        ) : (
          <ReportTable ArrayTickets={filteredTickets} />
        )}
      </div>
      </div>
    );
  }