import React, { useState, useEffect } from 'react';
import './Agent1Panel.css';

export default function Agent1Panel() {
    const [rawEmail, setRawEmail] = useState('');
    const [result, setResult] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState(null);

    // 1. Debounce Effect: Updates parameters automatically as the user types
    useEffect(() => {
        const handler = setTimeout(() => {
            if (rawEmail.trim().length > 0) {
                parseEmail(rawEmail);
            } else {
                setResult(null);
            }
        }, 600); // Wait 600ms after user stops typing to trigger the backend API

        return () => clearTimeout(handler);
    }, [rawEmail]);

    // 2. Fetch logic linking Frontend to Backend API
    const parseEmail = async (text) => {
        setLoading(true);
        setError(null);
        try {
            const response = await fetch('http://localhost:8000/api/v1/agent1/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: text })
            });
            if (!response.ok) {
                throw new Error(`API Error: ${response.statusText}`);
            }
            const data = await response.json();
            setResult(data);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    // Example Inputs for Testing
    const examples = {
        plain: "Hello, my 2022 Peugeot 208 has not started since this morning. My VIN is VF3CCHNZ1HE123456. I have around 35,000 km on the odometer.",
        eml: `From: "Marie Dubois" <marie.d@example.fr>
To: sav@stellantis.com
Date: Tue, 17 Mar 2026 14:11:00 +0000
Subject: Problème de batterie
MIME-Version: 1.0
Content-Type: multipart/mixed; boundary="boundary-string"

--boundary-string
Content-Type: text/html; charset="UTF-8"

<html><body><p>Bonjour,</p><p>Ma <b>Peugeot 208</b> ne démarre plus depuis ce matin.</p><p>Veuillez trouver la photo en PJ.</p></body></html>

--boundary-string
Content-Type: image/png; name="dashboard.png"
Content-Transfer-Encoding: base64

iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=
--boundary-string--`,
        arabic: "مرحبا، سيارتي جيب جراند شيروكي بها مشكلة في المحرك. يرجى المساعدة."
    };

    return (
        <div className="agent1-container">
            <h2>📥 Agent 1: Email Reception & Parsing</h2>
            <p>Type or paste an email below. The system automatically extracts, cleans, and detects language in real-time.</p>

            <div className="examples-bar">
                <span style={{ fontWeight: 600 }}>Test Examples: </span>
                <button onClick={() => setRawEmail(examples.plain)}>Plain English</button>
                <button onClick={() => setRawEmail(examples.eml)}>MIME/EML French (with Image)</button>
                <button onClick={() => setRawEmail(examples.arabic)}>Arabic Short</button>
            </div>

            <div className="split-view">
                <div className="input-section">
                    <textarea
                        value={rawEmail}
                        onChange={(e) => setRawEmail(e.target.value)}
                        placeholder="Paste raw email (headers + body) or just plain text here..."
                        rows={20}
                    />
                </div>

                <div className="output-section">
                    {loading && <div className="loading-spinner">Parsing email structure...</div>}
                    {error && <div className="error-box">{error}</div>}

                    {!loading && result && (
                        <div className="results-card">
                            <div className="result-row"><strong>🚘 VIN:</strong> <span className="badge">{result.vin || 'N/A'}</span></div>
                            <div className="result-row"><strong>🚙 Model:</strong> <span className="badge">{result.vehicle_model || 'N/A'}</span></div>
                            <div className="result-row"><strong>📏 Mileage:</strong> <span className="badge">{result.mileage ? `${result.mileage} km` : 'N/A'}</span></div>
                            <div className="result-row"><strong>🏷️ Category:</strong> <span className="badge">{result.category}</span></div>
                            <div className="result-row"><strong> Detected Language:</strong> <span className="badge">{result.language.toUpperCase()}</span></div>
                            <div className="result-row"><strong>🖼️ Contains Images:</strong> <span className={result.images ? "badge badge-true" : "badge badge-false"}>{result.images ? "Yes" : "No"}</span></div>

                            {(result.metadata.from || result.metadata.subject || result.metadata.date) && (
                                <div className="metadata-box">
                                    <h4>Metadata Extracted</h4>
                                    <ul><li><b>From:</b> {result.metadata.from}</li><li><b>Subject:</b> {result.metadata.subject}</li><li><b>Date:</b> {result.metadata.date}</li></ul>
                                </div>
                            )}

                            <div className="clean-text-box"><h4>Clean Normalized Text</h4><pre>{result.text}</pre></div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}