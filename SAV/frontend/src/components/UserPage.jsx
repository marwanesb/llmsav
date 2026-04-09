import React, { useState, useEffect } from 'react';
import './UserPage.css';

// ─── FIX 4: Decode MIME encoded-word subjects ─────────────────────────────────
// Handles =?UTF-8?Q?...?= (quoted-printable) and =?UTF-8?B?...?= (base64)
function decodeMimeEncodedWord(str) {
  if (!str || typeof str !== 'string') return str || '';
  try {
    return str.replace(/=\?([^?]+)\?([BQbq])\?([^?]*)\?=/g, (_match, _charset, encoding, text) => {
      try {
        if (encoding.toUpperCase() === 'B') {
          return decodeURIComponent(
            atob(text).split('').map(c => '%' + c.charCodeAt(0).toString(16).padStart(2, '0')).join('')
          );
        }
        if (encoding.toUpperCase() === 'Q') {
          return text
            .replace(/_/g, ' ')
            .replace(/=([0-9A-Fa-f]{2})/g, (_, hex) => decodeURIComponent('%' + hex));
        }
      } catch { /* fall through */ }
      return _match;
    });
  } catch {
    return str;
  }
}

// ─── FIX 1: Clean tracking noise from displayed email body ───────────────────
// Display-only — never mutates stored email data.
const TRACKING_PATTERNS = [
  /list-prefs\.com/i,
  /\bunsubscribe\b/i,
  /mailsuite/i,
  /email\s+tracked/i,
  /\bopt\s*out\b/i,
];

function cleanEmailBody(rawBody) {
  if (!rawBody) return '';
  const lines = rawBody.split('\n');
  const out = [];
  let inSig = false;

  for (const line of lines) {
    // Standard email signature delimiter: "-- " or "--" alone on a line
    if (/^--\s*$/.test(line) || /^--\s+\S/.test(line)) { inSig = true; }
    if (inSig) continue;

    // Drop lines containing tracking / marketing patterns
    if (TRACKING_PATTERNS.some(p => p.test(line))) continue;

    // Remove individual URLs longer than 100 chars, then trim excess whitespace
    const cleaned = line
      .replace(/https?:\/\/\S{100,}/g, '')
      .replace(/\s{2,}/g, ' ')
      .trimEnd();

    // If the line was nothing but a long URL, drop it entirely
    if (cleaned === '' && /https?:\/\//.test(line)) continue;

    out.push(cleaned);
  }

  return out.join('\n').trim();
}

// ─── Webhook Config Modal ─────────────────────────────────────────────────────
function WebhookModal({ initialEmail, onSave, onClose }) { // This component is duplicated in AdminPage.jsx and UserPage.jsx
  const [email, setEmail] = useState(initialEmail || '');

  function handleSave(e) {
    e.preventDefault();
    onSave(email.trim());
  }

  return (
    <div className="modal-backdrop" onClick={onClose} style={{ position: 'fixed', top: 0, left: 0, right: 0, bottom: 0, background: 'rgba(0,0,0,0.5)', zIndex: 1000, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <div className="modal-box" onClick={e => e.stopPropagation()} style={{ background: 'white', padding: '24px', borderRadius: '8px', width: '400px', boxShadow: '0 10px 25px rgba(0,0,0,0.2)' }}>
        <div className="modal-header" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px', alignItems: 'center' }}>
          <span className="modal-title" style={{ fontWeight: 'bold', fontSize: '18px', color: '#111827' }}>Configure Gmail Webhook</span>
          <button className="modal-close" onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: '16px', color: '#6b7280' }}>✕</button>
        </div>
        <form onSubmit={handleSave} className="modal-form">
          <div className="modal-row" style={{ marginBottom: '24px' }}>
            <label className="modal-label" style={{ display: 'block', marginBottom: '8px', fontSize: '14px', fontWeight: 500, color: '#374151' }}>Gmail Address to Monitor</label>
            <input
              className="modal-input"
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              placeholder="e.g. support@example.com"
              style={{ width: '100%', padding: '10px', border: '1px solid #d1d5db', borderRadius: '6px', boxSizing: 'border-box', fontSize: '14px' }}
            />
          </div>
          <div className="modal-actions" style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px' }}>
            <button type="button" className="crud-btn crud-btn--ghost" onClick={onClose} style={{ padding: '8px 16px', background: 'none', border: '1px solid #d1d5db', borderRadius: '6px', cursor: 'pointer', color: '#374151', fontWeight: 500 }}>Cancel</button>
            <button type="submit" className="crud-btn crud-btn--primary" style={{ padding: '8px 16px', background: '#002F6C', color: 'white', border: 'none', borderRadius: '6px', cursor: 'pointer', fontWeight: 500 }}>Save Configuration</button>
          </div>
        </form>
      </div>
    </div>
  );
}

// ─── Help Functions for Dates ───────────────────────────────────────────────
function timeAgo(isoString) {
  if (!isoString) return 'just now';
  const now = new Date();
  const past = new Date(isoString);
  let diff = Math.floor((now - past) / 1000);
  
  if (isNaN(diff)) return 'just now';
  if (diff < 0) diff = 0;
  if (diff < 60) return `Just now`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

export default function UserPage({ onSwitchRole }) {
  const [showWebhook, setShowWebhook] = useState(false);
  const [webhookEmail, setWebhookEmail] = useState(() => localStorage.getItem('sav_webhook_email') || '');
  const [inbox, setInbox] = useState(() => {
    try {
      const saved = localStorage.getItem('sav_user_inbox');
      return saved ? JSON.parse(saved) : [];
    } catch {
      return [];
    }
  });

  const [selectedEmailId, setSelectedEmailId] = useState(null);
  const [formData, setFormData] = useState({
    vin: '', vehicle_model: '', mileage: '', language: '', category: '', has_image: false
  });
  const [isAnalyzed, setIsAnalyzed] = useState(false);
  const [analyzeLoading, setAnalyzeLoading] = useState(false);
  const [submitLoading, setSubmitLoading] = useState(false);

  function handleSaveWebhook(email) {
    setWebhookEmail(email);
    localStorage.setItem('sav_webhook_email', email);
    setShowWebhook(false);
  }

  useEffect(() => {
    try {
      // Strip base64 attachments before saving — they are too large for localStorage.
      // Attachments stay in memory for the current session only.
      const lightweight = inbox.slice(0, 20).map(email => ({
        ...email,
        attachments: (email.attachments || []).map(att => ({
          filename: att.filename,
          mime_type: att.mime_type,
          // intentionally drop att.data (base64) — too heavy
        }))
      }));
      localStorage.setItem('sav_user_inbox', JSON.stringify(lightweight));
    } catch (e) {
      // If still full, clear it rather than crash
      console.warn('[UserPage] localStorage write failed, clearing inbox cache:', e.message);
      try { localStorage.removeItem('sav_user_inbox'); } catch {}
    }
  }, [inbox]);

  useEffect(() => {
    const fetchEmail = async () => {
      try {
        const res = await fetch('http://localhost:8000/api/v1/latest-email');
        if (res.ok) {
          const data = await res.json();
          if (data && data.found) {
            setInbox(prev => {
              // Prevent adding duplicate emails by checking the unique ID
              if (prev.some(e => e.id === data.id)) return prev;

              const newEmail = {
                ...data,
                id: data.id || Date.now().toString(),
                submittedAt: data.submitted_at || new Date().toISOString(),
                isNew: true,
                status: 'idle', // idle, analyzing, success
                extracted: null
              };
              return [newEmail, ...prev]; // Add to top of the list
            });
          }
        }
      } catch (e) {
        console.error("Fetch email error:", e);
      }
    };

    fetchEmail();
    const interval = setInterval(fetchEmail, 15000);
    return () => clearInterval(interval);
  }, []);

  const handleIgnore = (id) => {
    setInbox(prev => prev.filter(e => e.id !== id));
  };

  const handleSelect = (email) => {
    if (selectedEmailId === email.id) return;
    setSelectedEmailId(email.id);

    // Auto-complete if already analyzed
    if (email.extracted) {
      setFormData(email.extracted);
      setIsAnalyzed(true);
    } else {
      setIsAnalyzed(false);
      setFormData({ vin: '', vehicle_model: '', mileage: '', language: '', category: 'other', has_image: false });
    }

    setInbox(prev => prev.map(e => e.id === email.id ? { ...e, isNew: false } : e));
  };

  const handleAnalyze = async (email) => {
    setAnalyzeLoading(true);
    try {
      let combinedMessage = email.body || '';
      let extractedVinFromAgent2 = '';
      let extractedModelFromAgent2 = '';
      let extractedMileageFromAgent2 = '';
      let extractedLanguageFromAgent2 = '';
      let extractedImageDescriptionFromAgent2 = ''; // To collect all image descriptions and system notes
      let agent2AttemptedOnImage = false; // Flag to indicate if Agent 2 was attempted on any image
      let hasImage = false;

      // Process image attachments with Agent 2 if available
      if (email.attachments && email.attachments.length > 0) {
        hasImage = true;
        for (const att of email.attachments) {
          console.log(`Checking attachment: ${att.filename}, MIME type: ${att.mime_type}, Data present: ${!!att.data}`);
          const isImage = (att.mime_type && att.mime_type.startsWith('image/')) ||
            (att.filename && /\.(jpg|jpeg|png|gif|bmp|webp|tiff)$/i.test(att.filename));

          if (att.data && isImage) {
            agent2AttemptedOnImage = true;
            try {
              console.log(`Sending image ${att.filename} to Agent 2 for analysis...`);
              const detectedMimeType = att.mime_type || 'image/jpeg';
              const agent2Res = await fetch('http://localhost:8000/api/v1/agent2/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                  base64_image: att.data,
                  filename: att.filename,
                  mime_type: detectedMimeType
                })
              });
              if (agent2Res.ok) {
                const agent2Data = await agent2Res.json();
                console.log("Agent 2 Extracted Data:", agent2Data);

                if (agent2Data.vin && agent2Data.vin !== "UNKNOWNVIN0" && !extractedVinFromAgent2) {
                  extractedVinFromAgent2 = agent2Data.vin;
                }
                if (agent2Data.make_model && !extractedModelFromAgent2) {
                  extractedModelFromAgent2 = agent2Data.make_model;
                }
                if (agent2Data.image_description) {
                  combinedMessage += `\n\n[Image (${att.filename}) description: ${agent2Data.image_description}]`;
                }
              } else {
                const errorBody = await agent2Res.json();
                console.error(`Agent 2 API Error for ${att.filename}: Status ${agent2Res.status}, Detail:`, errorBody.detail || agent2Res.statusText);
                combinedMessage += `\n\n[System Note: Agent 2 (Image Analysis) failed for ${att.filename}. Status: ${agent2Res.status}. Detail: ${errorBody.detail || 'Check backend logs.'}]`;
              }
            } catch (err) {
              console.error(`Agent 2 network/processing error for ${att.filename}:`, err);
              combinedMessage += `\n\n[System Note: Agent 2 (Image Analysis) encountered a network or processing error for ${att.filename}. Check browser console and backend logs.]`;
            }
          }
        }
      }

      // Now run Agent 1 on the (potentially enriched) text
      const msgTextForAgent1 = `From: ${email.from}\nSubject: ${email.subject}\n\n${combinedMessage}`;
      console.log("Sending combined message to Agent 1:", msgTextForAgent1);
      const agent1Res = await fetch('http://localhost:8000/api/v1/agent1/analyze', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: msgTextForAgent1 })
      });
      const agent1Data = await agent1Res.json();
      console.log("Agent 1 Extracted Data:", agent1Data);
      const extractedData = {
        vin: extractedVinFromAgent2 || agent1Data.vin || '',
        vehicle_model: extractedModelFromAgent2 || agent1Data.vehicle_model || '',
        mileage: extractedMileageFromAgent2 || agent1Data.mileage || '',
        language: extractedLanguageFromAgent2 || agent1Data.language || '',
        category: agent1Data.category || 'other',
        has_image: hasImage
      };
      setFormData(extractedData);
      setInbox(prev => prev.map(e => e.id === email.id ? { ...e, extracted: extractedData } : e));
      setIsAnalyzed(true);
    } catch (err) {
      console.error(err);
      alert('Failed to analyze email.');
    } finally {
      setAnalyzeLoading(false);
    }
  };

  const handleSubmitEmail = async (email) => {
    setSubmitLoading(true);
    try {
      const submitPayload = {
        id: email.id || Date.now().toString(),
        sender: email.from || 'Unknown Sender',
        subject: email.subject || 'Support Request',
        customer_message: email.body || '',
        vin: formData.vin || '',
        model: formData.vehicle_model || '',
        mileage: formData.mileage ? String(formData.mileage) : "",
        language: formData.language || '',
        category: formData.category || '',
        attachments: email.attachments || []
      };

      await fetch('http://localhost:8000/api/v1/tickets/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(submitPayload)
      });

      setInbox(prev => prev.map(e => e.id === email.id ? { ...e, status: 'success' } : e));
      
      // Snappier redirect to Admin Panel after success
      if (onSwitchRole) {
        setTimeout(() => {
          onSwitchRole(email.id);
          window.scrollTo({ top: 0, behavior: 'smooth' });
        }, 400); // Reduced from 1200ms for better UX
      }

    } catch (err) {
      console.error(err);
      alert('Failed to submit email.');
    } finally {
      setSubmitLoading(false);
    }
  };

  return (
    <div className="user-page">
      {showWebhook && <WebhookModal initialEmail={webhookEmail} onSave={handleSaveWebhook} onClose={() => setShowWebhook(false)} />}

      {/* Welcome hero */}
      <div className="user-hero" style={{ position: 'relative' }}>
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
              Experiencing an issue with your Stellantis vehicle? Tell us about it and our team will respond with a personalised solution.
            </p>
          </div>
          <div style={{ position: 'absolute', top: '24px', right: '24px' }}>
            <button
              onClick={() => setShowWebhook(true)}
              style={{ background: webhookEmail ? 'rgba(16, 185, 129, 0.2)' : 'rgba(255,255,255,0.1)', color: webhookEmail ? '#10b981' : 'white', border: `1px solid ${webhookEmail ? '#10b981' : 'rgba(255,255,255,0.3)'}`, padding: '8px 14px', borderRadius: '6px', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13px', fontWeight: 500, backdropFilter: 'blur(4px)' }}
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                <polyline points="22,6 12,13 2,6" />
              </svg>
              {webhookEmail ? 'Webhook Active' : 'Setup Webhook'}
            </button>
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

      {inbox.length > 0 && (
        <div style={{ maxWidth: '1200px', margin: '24px auto 0', padding: '0 28px' }}>
          <div className="inbox-section-header">
            <h2 className="inbox-header-title">
              <svg className="inbox-header-icon" width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                <polyline points="22,6 12,13 2,6" />
              </svg>
              Live Service Inbox
            </h2>
            <button className="clear-inbox-btn" onClick={() => { if (window.confirm('Clear all local inbox emails?')) { setInbox([]); localStorage.removeItem('sav_user_inbox'); setSelectedEmailId(null); } }}>
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M3 6h18m-2 0v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6m3 0V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
              </svg>
              Clear Inbox
            </button>
          </div>
          <div className={`inbox-panels${selectedEmailId ? ' inbox-panels--has-detail' : ''}`}>
            {/* LEFT COLUMN: Email List */}
            <div className="inbox-list-premium">
              {inbox.map(email => {
                const isSelected = selectedEmailId === email.id;
                return (
                  <div
                    key={email.id}
                    onClick={() => handleSelect(email)}
                    className={`email-card-premium ${isSelected ? 'email-card-premium--selected' : ''}`}
                  >
                    <button
                      className="card-quick-delete"
                      onClick={(e) => { e.stopPropagation(); handleIgnore(email.id); }}
                      title="Delete this request"
                    >
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <path d="M3 6h18m-2 0v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6m3 0V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
                      </svg>
                    </button>
                    <div className="card-top-row">
                      <div className="sender-info">
                        {email.isNew && <span className="new-badge-refined">New</span>}
                        <span className="sender-name-premium">
                          {email.from.split('<')[0].trim()}
                        </span>
                      </div>
                      <div className="received-time-premium">{timeAgo(email.submittedAt)}</div>
                    </div>
                    <div className="subject-line-premium">
                      <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0 }}>
                        <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                      </svg>
                      <span className="subject-text">{decodeMimeEncodedWord(email.subject)}</span>
                      {email.attachments && email.attachments.length > 0 && (
                        <svg className="attachment-icon-refined" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0 }}>
                          <path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84l-8.59 8.59a2 2 0 0 1-2.83-2.83l8.49-8.48" />
                        </svg>
                      )}
                    </div>
                    <div className="body-preview-premium">
                      {email.body
                        ? (cleanEmailBody(email.body).substring(0, 80) || email.body.substring(0, 80)) + '…'
                        : 'No content preview available'}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* RIGHT COLUMN: Email Detail */}
            <div className="detail-view-premium">
              {/* FIX 3: back button — visible only on mobile/tablet via CSS */}
              <button
                className="detail-back-btn"
                onClick={() => setSelectedEmailId(null)}
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M19 12H5M12 5l-7 7 7 7"/>
                </svg>
                Back to Inbox
              </button>

              {!selectedEmailId ? (
                <div className="empty-state-card">
                  <div className="empty-state-illustration">
                    <svg width="64" height="64" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round">
                      <circle cx="12" cy="12" r="10" />
                      <path d="M12 16v-4m0-4h.01" />
                    </svg>
                  </div>
                  <p className="empty-state-text">Select a request from the list to view technical details</p>
                </div>
              ) : (
                (() => {
                  const email = inbox.find(e => e.id === selectedEmailId);
                  if (!email) return null;

                  return (
                    <div>
                      {/* Header */}
                      <div style={{ borderBottom: '1px solid #f1f5f9', paddingBottom: '20px', marginBottom: '24px' }}>
                        <h3 style={{ fontSize: '22px', fontWeight: '800', color: '#0f172a', margin: '0 0 16px 0', letterSpacing: '-0.02em' }}>{decodeMimeEncodedWord(email.subject)}</h3>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                            <div style={{ background: 'linear-gradient(135deg, #002F6C, #1e40af)', borderRadius: '10px', width: '40px', height: '40px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: '800', color: '#fff', fontSize: '15px' }}>
                              {email.from.charAt(0).toUpperCase()}
                            </div>
                            <div>
                              <div style={{ fontWeight: 700, color: '#1e293b', fontSize: '15px' }}>{email.from.split('<')[0].trim()}</div>
                              <div style={{ fontSize: '12px', color: '#64748b', fontWeight: '500' }}>{email.from.match(/<(.+)>/)?.[1] || email.from}</div>
                            </div>
                          </div>
                          <div className="received-time-premium" style={{ fontSize: '13px' }}>{timeAgo(email.submittedAt)}</div>
                        </div>
                      </div>

                      {email.status === 'success' ? (
                        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                          <div style={{ color: '#065f46', fontWeight: '700', display: 'flex', alignItems: 'center', gap: '10px', background: '#ecfdf5', padding: '20px', borderRadius: '12px', border: '1px solid #a7f3d0', fontSize: '15px' }}>
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                              <polyline points="20 6 9 17 4 12" />
                            </svg>
                            Ticket successfully synchronized with the Admin Panel
                          </div>
                          {/* FIX 2: outlined resync button with confirmation + tooltip */}
                          <button
                            className="resync-btn"
                            title="Re-run the AI pipeline on this email"
                            onClick={() => {
                              if (!window.confirm('Are you sure you want to re-synchronize this request?')) return;
                              setInbox(prev => prev.map(e => e.id === email.id ? { ...e, status: 'pending' } : e));
                              setIsAnalyzed(true);
                            }}
                          >
                            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                              <path d="M23 4v6h-6M1 20v-6h6"/>
                              <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"/>
                            </svg>
                            Modify and Re-Synchronize
                          </button>
                        </div>
                      ) : (
                        <>
                          {/* Body — FIX 1: cleaned for display only, stored data untouched */}
                          <div style={{ fontSize: '15px', color: '#334155', whiteSpace: 'pre-wrap', lineHeight: '1.7', marginBottom: '32px', background: '#f8fafc', padding: '24px', borderRadius: '12px', border: '1px solid #f1f5f9', fontWeight: '450' }}>
                            {cleanEmailBody(email.body) || 'Email content is empty.'}
                          </div>

                          {/* Image Gallery Refined */}
                          {email.attachments && email.attachments.length > 0 && (
                            <div style={{ marginBottom: '32px', display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
                              {email.attachments.map((att, i) => (
                                att.data ? <img key={i} src={att.data} alt={att.filename || 'attachment'} style={{ maxWidth: '100%', maxHeight: '400px', borderRadius: '12px', border: '1px solid #e2e8f0', boxShadow: '0 4px 12px rgba(0,0,0,0.06)' }} /> : null
                              ))}
                            </div>
                          )}

                          {!isAnalyzed ? (
                            <div style={{ display: 'flex', gap: '14px', alignItems: 'center' }}>
                              <button
                                onClick={() => handleAnalyze(email)}
                                disabled={analyzeLoading}
                                className="resend-premium-btn"
                                style={{
                                  fontSize: '15px',
                                  padding: '12px 28px',
                                  height: '48px',
                                  width: 'fit-content'
                                }}
                              >
                                {analyzeLoading ? (
                                  <><span className="spinner" style={{ width: '16px', height: '16px', borderWidth: '2px', borderColor: 'white', borderRightColor: 'transparent' }} /> Processing...</>
                                ) : (
                                  <>
                                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                                      <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14" />
                                      <polyline points="22 4 12 14.01 9 11.01" />
                                    </svg>
                                    Technical Analysis
                                  </>
                                )}
                              </button>
                              <button
                                onClick={() => handleIgnore(email.id)}
                                className="clear-inbox-btn"
                                style={{
                                  fontSize: '15px',
                                  padding: '12px 24px',
                                  borderRadius: '10px',
                                  height: '48px',
                                  borderColor: '#fee2e2',
                                  boxShadow: '0 2px 8px rgba(239, 68, 68, 0.05)',
                                  marginLeft: 'auto'
                                }}
                              >
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                                  <path d="M3 6h18m-2 0v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6m3 0V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" />
                                </svg>
                                Delete Request
                              </button>
                            </div>
                          ) : (
                            <div className="extracted-details-card">
                              <h4 className="details-title-refined">
                                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" style={{ marginRight: '10px', verticalAlign: 'middle' }}>
                                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                                  <polyline points="14 2 14 8 20 8" />
                                  <line x1="16" y1="13" x2="8" y2="13" />
                                  <line x1="16" y1="17" x2="8" y2="17" />
                                  <polyline points="10 9 9 9 8 9" />
                                </svg>
                                Technical Summary
                              </h4>
                              <div className="details-grid-refined">
                                <div>
                                  <label className="form-label-refined">VIN Identifier</label>
                                  <input type="text" className="form-input-refined" value={formData.vin} onChange={e => setFormData({ ...formData, vin: e.target.value })} placeholder="Enter VIN..." />
                                </div>
                                <div>
                                  <label className="form-label-refined">Vehicle Model</label>
                                  <input type="text" className="form-input-refined" value={formData.vehicle_model} onChange={e => setFormData({ ...formData, vehicle_model: e.target.value })} placeholder="e.g. Peugeot 208" />
                                </div>
                                <div>
                                  <label className="form-label-refined">Mileage (km)</label>
                                  <input type="number" className="form-input-refined" value={formData.mileage} onChange={e => setFormData({ ...formData, mileage: e.target.value })} placeholder="e.g. 45000" />
                                </div>
                                <div>
                                  <label className="form-label-refined">Support Language</label>
                                  <select className="form-input-refined" value={formData.language} onChange={e => setFormData({ ...formData, language: e.target.value })}>
                                    <option value="">Auto-detect</option>
                                    <option value="fr">French</option>
                                    <option value="en">English</option>
                                    <option value="es">Spanish</option>
                                    <option value="de">German</option>
                                    <option value="it">Italian</option>
                                    <option value="ar">Arabic</option>
                                  </select>
                                </div>
                                <div>
                                  <label className="form-label-refined">Case Category</label>
                                  <select className="form-input-refined" value={formData.category} onChange={e => setFormData({ ...formData, category: e.target.value })}>
                                    <option value="other">General Inquiry</option>
                                    <option value="warranty">Warranty Claim</option>
                                    <option value="breakdown">Roadside Assistance</option>
                                    <option value="maintenance">Maintenance/Service</option>
                                    <option value="recall">Safety Recall</option>
                                    <option value="billing">Billing/Accounts</option>
                                    <option value="software">Connectivity/Software</option>
                                  </select>
                                </div>
                                <div>
                                  <label className="form-label-refined">Document Evidence</label>
                                  <div className="form-input-refined" style={{ display: 'flex', alignItems: 'center', gap: '8px', background: formData.has_image ? '#f0fdf4' : '#f8fafc', color: formData.has_image ? '#10b981' : '#94a3b8' }}>
                                    <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
                                      {formData.has_image ? <polyline points="20 6 9 17 4 12" /> : <line x1="18" y1="6" x2="6" y2="18" />}
                                    </svg>
                                    {formData.has_image ? 'Evidence detected' : 'No documentation'}
                                  </div>
                                </div>
                              </div>
                              <div style={{ display: 'flex', gap: '14px', justifyContent: 'flex-end', borderTop: '1px solid #e2e8f0', paddingTop: '28px' }}>
                                <button
                                  onClick={() => { setIsAnalyzed(false); }}
                                  className="clear-inbox-btn"
                                  style={{ fontSize: '14px', padding: '10px 20px', border: '1px solid #e2e8f0', color: '#64748b' }}
                                >
                                  Cancel
                                </button>
                                <button
                                  onClick={() => handleSubmitEmail(email)}
                                  disabled={submitLoading}
                                  className="resend-premium-btn"
                                  style={{ background: submitLoading ? '#94a3b8' : 'linear-gradient(135deg, #059669 0%, #10b981 100%)', boxShadow: submitLoading ? 'none' : '0 4px 12px rgba(5, 150, 105, 0.2)' }}
                                >
                                  {submitLoading ? (
                                    <><span className="spinner" style={{ width: '16px', height: '16px', borderWidth: '2px', borderColor: 'white', borderRightColor: 'transparent' }} /> Sending...</>
                                  ) : (
                                    <>
                                      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                                        <line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" />
                                      </svg>
                                      Submit to Agent Panel
                                    </>
                                  )}
                                </button>
                              </div>
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  );
                })()
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
