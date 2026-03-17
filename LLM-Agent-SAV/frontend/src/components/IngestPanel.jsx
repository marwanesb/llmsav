import React, { useState, useRef } from 'react';
import './IngestPanel.css';
import { ingestFile } from '../api/client';

const ACCEPTED_TYPES = '.pdf,.txt,.docx,.md,.csv';

export default function IngestPanel() {
  const [file, setFile] = useState(null);
  const [dragging, setDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const fileInputRef = useRef();

  function handleFileDrop(e) {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files[0];
    if (dropped) {
      setFile(dropped);
      setResult(null);
      setError(null);
    }
  }

  function handleFileChange(e) {
    const selected = e.target.files[0];
    if (selected) {
      setFile(selected);
      setResult(null);
      setError(null);
    }
  }

  async function handleUpload() {
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await ingestFile(file);
      setResult(res);
    } catch (err) {
      setError(err?.response?.data?.detail || err?.message || 'Upload failed');
    } finally {
      setLoading(false);
    }
  }

  function clearFile() {
    setFile(null);
    setResult(null);
    setError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  }

  function formatSize(bytes) {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  }

  return (
    <div className="ingest-page">
      <div className="ingest-card">
        <div className="ingest-card-header">
          <div className="card-icon card-icon--blue">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="2">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
              <polyline points="14,2 14,8 20,8"/>
              <line x1="12" y1="18" x2="12" y2="12"/>
              <line x1="9" y1="15" x2="15" y2="15"/>
            </svg>
          </div>
          <div>
            <h2 className="ingest-title">Knowledge Base Ingestion</h2>
            <p className="ingest-subtitle">Upload documents to expand the AI&apos;s knowledge base</p>
          </div>
        </div>

        {/* Drop zone */}
        <div
          id="drop-zone"
          className={`drop-zone ${dragging ? 'drop-zone--dragging' : ''} ${file ? 'drop-zone--has-file' : ''}`}
          onDragOver={e => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleFileDrop}
          onClick={() => !file && fileInputRef.current?.click()}
          role="button"
          tabIndex={0}
          onKeyDown={e => e.key === 'Enter' && fileInputRef.current?.click()}
        >
          {file ? (
            <div className="file-preview">
              <div className="file-icon">
                <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#002F6C" strokeWidth="1.5">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                  <polyline points="14,2 14,8 20,8"/>
                </svg>
              </div>
              <div className="file-info">
                <p className="file-name">{file.name}</p>
                <p className="file-size">{formatSize(file.size)}</p>
              </div>
              <button className="file-remove-btn" onClick={e => { e.stopPropagation(); clearFile(); }}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18"/>
                  <line x1="6" y1="6" x2="18" y2="18"/>
                </svg>
              </button>
            </div>
          ) : (
            <div className="drop-zone-content">
              <div className="drop-zone-icon">
                <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#9ca3af" strokeWidth="1.5">
                  <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                  <polyline points="17,8 12,3 7,8"/>
                  <line x1="12" y1="3" x2="12" y2="15"/>
                </svg>
              </div>
              <p className="drop-zone-text">Drag and drop a file here</p>
              <p className="drop-zone-sub">or <span className="drop-zone-link">browse to upload</span></p>
              <p className="drop-zone-types">Supported: PDF, TXT, DOCX, MD, CSV</p>
            </div>
          )}
          <input
            ref={fileInputRef}
            type="file"
            accept={ACCEPTED_TYPES}
            style={{ display: 'none' }}
            onChange={handleFileChange}
            id="file-input"
          />
        </div>

        {/* Upload button */}
        <button
          id="upload-btn"
          className={`upload-btn ${loading ? 'upload-btn--loading' : ''}`}
          onClick={handleUpload}
          disabled={!file || loading}
        >
          {loading ? (
            <>
              <span className="spinner" />
              Uploading &amp; Indexing…
            </>
          ) : (
            <>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="17,8 12,3 7,8"/>
                <line x1="12" y1="3" x2="12" y2="15"/>
              </svg>
              Upload to Knowledge Base
            </>
          )}
        </button>

        {/* Success result */}
        {result && (
          <div className="ingest-result ingest-result--success">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#166534" strokeWidth="2">
              <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/>
              <polyline points="22,4 12,14.01 9,11.01"/>
            </svg>
            <div>
              <p className="ingest-result-title">Document Indexed Successfully</p>
              <p className="ingest-result-sub">
                <strong>{result.chunks_indexed}</strong> chunks indexed from <em>{result.source_id}</em>
              </p>
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="ingest-result ingest-result--error">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#b91c1c" strokeWidth="2">
              <circle cx="12" cy="12" r="10"/>
              <line x1="12" y1="8" x2="12" y2="12"/>
              <line x1="12" y1="16" x2="12.01" y2="16"/>
            </svg>
            <div>
              <p className="ingest-result-title" style={{ color: '#b91c1c' }}>Ingestion Failed</p>
              <p className="ingest-result-sub">{error}</p>
            </div>
          </div>
        )}
      </div>

      {/* Info card */}
      <div className="info-card">
        <h3 className="info-card-title">How it works</h3>
        <div className="info-steps">
          {[
            { icon: '📄', step: 'Upload a document (PDF, DOCX, TXT, etc.)' },
            { icon: '✂️', step: 'The AI splits it into semantic chunks' },
            { icon: '🔢', step: 'Each chunk is embedded into the vector database' },
            { icon: '🔍', step: 'Future tickets matched against your knowledge base' },
          ].map((item, i) => (
            <div key={i} className="info-step">
              <span className="info-step-icon">{item.icon}</span>
              <span className="info-step-text">{item.step}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
