import React, { useState, useEffect } from 'react';
import './UserPage.css';

// ─── Webhook Config Modal ─────────────────────────────────────────────────────
function WebhookModal({ initialEmail, onSave, onClose }) {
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

export default function UserPage() {
    const [showWebhook, setShowWebhook] = useState(false);
    const [webhookEmail, setWebhookEmail] = useState(() => localStorage.getItem('sav_webhook_email') || '');
    const [inbox, setInbox] = useState(() => {
        const saved = localStorage.getItem('sav_user_inbox');
        return saved ? JSON.parse(saved) : [];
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
            // Only save lightweight metadata, not full bodies or attachments
            const lightweight = inbox.map(({ id, from, subject, receivedAt, isNew, status }) => ({
                id, from, subject, receivedAt, isNew, status
            }));
            const serialized = JSON.stringify(lightweight);
            if (serialized.length < 2 * 1024 * 1024) { // 2MB limit
                localStorage.setItem('sav_user_inbox', serialized);
            } else {
                // Too large — only keep last 20 emails
                localStorage.setItem('sav_user_inbox', JSON.stringify(lightweight.slice(0, 20)));
            }
        } catch (e) {
            console.warn('Inbox cache failed:', e);
            localStorage.removeItem('sav_user_inbox');
        }
    }, [inbox]);

    useEffect(() => {
        const fetchEmail = async () => {
            try {
                const res = await fetch('http://localhost:8000/api/v1/latest-email');
                if (res.ok) {
                    const data = await res.json();
                    if (data && data.found && !data.already_processed) {
                        setInbox(prev => {
                            // Check by ID instead of subject/body so identical test emails can pass through
                            if (prev.some(e => e.id === data.id)) return prev;

                            const newEmail = {
                                ...data,
                                id: Date.now().toString(),
                                receivedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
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
        setIsAnalyzed(false);
        setFormData({ vin: '', vehicle_model: '', mileage: '', language: '', category: '', has_image: false });
        setInbox(prev => prev.map(e => e.id === email.id ? { ...e, isNew: false } : e));
    };

    const handleAnalyze = async (email) => {
        setAnalyzeLoading(true);
        try {
            const msgText = `From: ${email.from}\nSubject: ${email.subject}\n\n${email.body || ''}`;
            const res = await fetch('http://localhost:8000/api/v1/agent1/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: msgText })
            });
            const data = await res.json();
            setFormData({
                vin: data.vin || '',
                vehicle_model: data.vehicle_model || '',
                mileage: data.mileage || '',
                language: data.language || '',
                category: data.category || '',
                has_image: data.images || (email.attachments && email.attachments.length > 0) ? true : false
            });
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
            setSelectedEmailId(null);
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
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                        <h2 style={{ fontSize: '20px', fontWeight: 'bold', margin: 0, color: '#111827', display: 'flex', alignItems: 'center', gap: '8px' }}>
                            📥 Live Email Inbox
                        </h2>
                        <button onClick={() => { if (window.confirm('Clear all local inbox emails?')) { setInbox([]); localStorage.removeItem('sav_user_inbox'); setSelectedEmailId(null); } }} style={{ padding: '6px 12px', background: '#fef2f2', color: '#b91c1c', border: '1px solid #fecaca', borderRadius: '6px', fontSize: '13px', fontWeight: '600', cursor: 'pointer' }}>🗑️ Clear Inbox</button>
                    </div>
                    <div style={{ display: 'flex', gap: '24px', alignItems: 'flex-start' }}>
                        {/* LEFT COLUMN: Email List */}
                        <div style={{ width: '350px', flexShrink: 0, display: 'flex', flexDirection: 'column', gap: '12px', maxHeight: '800px', overflowY: 'auto', paddingRight: '8px' }}>
                            {inbox.map(email => {
                                const isSelected = selectedEmailId === email.id;
                                return (
                                    <div
                                        key={email.id}
                                        onClick={() => handleSelect(email)}
                                        style={{
                                            background: isSelected ? '#f0f4ff' : '#ffffff',
                                            borderRadius: '8px',
                                            border: `1px solid ${isSelected ? '#002F6C' : '#e5e7eb'}`,
                                            padding: '16px',
                                            cursor: 'pointer',
                                            transition: 'all 0.2s',
                                            boxShadow: isSelected ? '0 2px 4px rgba(0,0,0,0.1)' : '0 1px 2px rgba(0,0,0,0.05)'
                                        }}
                                    >
                                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '8px' }}>
                                            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                                {email.isNew && <span style={{ background: '#10b981', color: 'white', fontSize: '10px', fontWeight: 'bold', padding: '2px 6px', borderRadius: '4px' }}>NEW</span>}
                                                <span style={{ fontWeight: '600', color: '#111827', fontSize: '14px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis', maxWidth: email.isNew ? '120px' : '160px' }}>
                                                    📧 {email.from.split('<')[0].trim()}
                                                </span>
                                            </div>
                                            <div style={{ fontSize: '12px', color: '#6b7280', whiteSpace: 'nowrap' }}>🕐 {email.receivedAt}</div>
                                        </div>
                                        <div style={{ fontSize: '14px', fontWeight: '500', color: '#374151', marginBottom: '6px', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                            📋 {email.subject} {email.attachments && email.attachments.length > 0 && '📎'}
                                        </div>
                                        <div style={{ fontSize: '13px', color: '#6b7280', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                            💬 {email.body ? email.body.substring(0, 50) + '...' : 'No content'}
                                        </div>
                                    </div>
                                );
                            })}
                        </div>

                        {/* RIGHT COLUMN: Email Detail */}
                        <div style={{ flex: 1, background: '#ffffff', borderRadius: '8px', border: '1px solid #e5e7eb', padding: '24px', boxShadow: '0 1px 3px rgba(0,0,0,0.05)', minHeight: '400px' }}>
                            {!selectedEmailId ? (
                                <div style={{ height: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', color: '#6b7280', marginTop: '60px' }}>
                                    <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1">
                                        <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                                        <polyline points="22,6 12,13 2,6" />
                                    </svg>
                                    <p style={{ marginTop: '16px', fontSize: '16px' }}>Select an email to view details</p>
                                </div>
                            ) : (
                                (() => {
                                    const email = inbox.find(e => e.id === selectedEmailId);
                                    if (!email) return null;

                                    return (
                                        <div>
                                            {/* Header */}
                                            <div style={{ borderBottom: '1px solid #e5e7eb', paddingBottom: '16px', marginBottom: '20px' }}>
                                                <h3 style={{ fontSize: '20px', fontWeight: 'bold', color: '#111827', margin: '0 0 12px 0' }}>{email.subject}</h3>
                                                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '14px', color: '#4b5563' }}>
                                                        <div style={{ background: '#e5e7eb', borderRadius: '50%', width: '32px', height: '32px', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 'bold', color: '#374151' }}>
                                                            {email.from.charAt(0).toUpperCase()}
                                                        </div>
                                                        <span style={{ fontWeight: 600, color: '#111827' }}>{email.from}</span>
                                                    </div>
                                                    <div style={{ fontSize: '13px', color: '#6b7280' }}>{email.receivedAt}</div>
                                                </div>
                                            </div>

                                            {email.status === 'success' ? (
                                                <div style={{ color: '#166534', fontWeight: '600', display: 'flex', alignItems: 'center', gap: '6px', marginTop: '12px', background: '#f0fdf4', padding: '16px', borderRadius: '6px', border: '1px solid #bbf7d0' }}>
                                                    ✅ Ticket sent to Admin Panel successfully!
                                                </div>
                                            ) : (
                                                <>
                                                    {/* Body */}
                                                    <div style={{ fontSize: '15px', color: '#374151', whiteSpace: 'pre-wrap', lineHeight: '1.6', marginBottom: '24px', background: '#f9fafb', padding: '16px', borderRadius: '6px', border: '1px solid #f3f4f6' }}>
                                                        {email.body || 'No content'}
                                                    </div>

                                                    {/* Attached Images preview */}
                                                    {email.attachments && email.attachments.length > 0 && (
                                                        <div style={{ marginBottom: '24px', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                                                            {email.attachments.map((att, i) => (
                                                                att.data ? <img key={i} src={att.data} alt={att.filename || 'attachment'} style={{ maxWidth: '100%', maxHeight: '300px', borderRadius: '6px', border: '1px solid #e5e7eb', boxShadow: '0 1px 3px rgba(0,0,0,0.1)' }} /> : null
                                                            ))}
                                                        </div>
                                                    )}

                                                    {!isAnalyzed ? (
                                                        <div style={{ display: 'flex', gap: '12px' }}>
                                                            <button onClick={() => handleAnalyze(email)} disabled={analyzeLoading} style={{ background: '#002F6C', color: 'white', padding: '10px 20px', border: 'none', borderRadius: '6px', fontWeight: '600', cursor: analyzeLoading ? 'not-allowed' : 'pointer', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '15px' }}>
                                                                {analyzeLoading ? <><span className="spinner" style={{ width: '16px', height: '16px', borderWidth: '2px', borderColor: 'white', borderRightColor: 'transparent' }} /> 🤖 Analyzing...</> : '🤖 Analyze'}
                                                            </button>
                                                            <button onClick={() => handleIgnore(email.id)} style={{ background: 'white', color: '#ef4444', padding: '10px 20px', border: '1px solid #ef4444', borderRadius: '6px', fontWeight: '600', cursor: 'pointer', fontSize: '15px' }}>
                                                                ❌ Ignore
                                                            </button>
                                                        </div>
                                                    ) : (
                                                        <div style={{ background: '#f0f4ff', padding: '24px', borderRadius: '8px', border: '1px solid #c7d4f0' }}>
                                                            <h4 style={{ margin: '0 0 20px 0', color: '#002F6C', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '16px' }}>
                                                                📝 Agent 1 Extracted Details
                                                            </h4>
                                                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '24px' }}>
                                                                <div>
                                                                    <label style={{ display: 'block', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px', color: '#374151' }}>VIN</label>
                                                                    <input type="text" value={formData.vin} onChange={e => setFormData({ ...formData, vin: e.target.value })} style={{ width: '100%', padding: '10px', border: '1px solid #d1d5db', borderRadius: '6px', boxSizing: 'border-box' }} />
                                                                </div>
                                                                <div>
                                                                    <label style={{ display: 'block', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px', color: '#374151' }}>Vehicle Model</label>
                                                                    <input type="text" value={formData.vehicle_model} onChange={e => setFormData({ ...formData, vehicle_model: e.target.value })} style={{ width: '100%', padding: '10px', border: '1px solid #d1d5db', borderRadius: '6px', boxSizing: 'border-box' }} />
                                                                </div>
                                                                <div>
                                                                    <label style={{ display: 'block', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px', color: '#374151' }}>Mileage (km)</label>
                                                                    <input type="number" value={formData.mileage} onChange={e => setFormData({ ...formData, mileage: e.target.value })} style={{ width: '100%', padding: '10px', border: '1px solid #d1d5db', borderRadius: '6px', boxSizing: 'border-box' }} />
                                                                </div>
                                                                <div>
                                                                    <label style={{ display: 'block', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px', color: '#374151' }}>Response Language</label>
                                                                    <select value={formData.language} onChange={e => setFormData({ ...formData, language: e.target.value })} style={{ width: '100%', padding: '10px', border: '1px solid #d1d5db', borderRadius: '6px', boxSizing: 'border-box', background: 'white' }}>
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
                                                                    <label style={{ display: 'block', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px', color: '#374151' }}>Category</label>
                                                                    <select value={formData.category} onChange={e => setFormData({ ...formData, category: e.target.value })} style={{ width: '100%', padding: '10px', border: '1px solid #d1d5db', borderRadius: '6px', boxSizing: 'border-box', background: 'white' }}>
                                                                        <option value="other">Other</option>
                                                                        <option value="warranty">Warranty</option>
                                                                        <option value="breakdown">Breakdown</option>
                                                                        <option value="maintenance">Maintenance</option>
                                                                        <option value="recall">Recall</option>
                                                                        <option value="billing">Billing</option>
                                                                        <option value="software">Software</option>
                                                                    </select>
                                                                </div>
                                                                <div>
                                                                    <label style={{ display: 'block', fontSize: '13px', fontWeight: 'bold', marginBottom: '6px', color: '#374151' }}>Image Detected</label>
                                                                    <div style={{ padding: '10px', background: 'white', border: '1px solid #d1d5db', borderRadius: '6px', color: formData.has_image ? '#10b981' : '#6b7280', fontWeight: 'bold', fontSize: '14px', boxSizing: 'border-box', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                                                        {formData.has_image ? '🖼️ Yes' : '❌ No'}
                                                                    </div>
                                                                </div>
                                                            </div>
                                                            <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end', borderTop: '1px solid #c7d4f0', paddingTop: '20px' }}>
                                                                <button onClick={() => { setIsAnalyzed(false); }} style={{ background: 'white', color: '#374151', padding: '10px 20px', border: '1px solid #d1d5db', borderRadius: '6px', fontWeight: '600', cursor: 'pointer', fontSize: '15px' }}>Cancel</button>
                                                                <button onClick={() => handleSubmitEmail(email)} disabled={submitLoading} style={{ background: '#166534', color: 'white', padding: '10px 24px', border: 'none', borderRadius: '6px', fontWeight: '600', cursor: submitLoading ? 'not-allowed' : 'pointer', display: 'flex', alignItems: 'center', gap: '8px', fontSize: '15px' }}>
                                                                    {submitLoading ? <><span className="spinner" style={{ width: '16px', height: '16px', borderWidth: '2px', borderColor: 'white', borderRightColor: 'transparent' }} /> Submitting...</> : '✅ Submit to Admin'}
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
