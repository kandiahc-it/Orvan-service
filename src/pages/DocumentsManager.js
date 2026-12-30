import React, { useState, useEffect } from 'react';
import { 
  FileText, 
  Upload, 
  Globe, 
  PlusCircle, 
  Trash2, 
  ShieldCheck, 
  Search, 
  CheckCircle, 
  AlertCircle
} from 'lucide-react';
import api from '../services/api';
import './Dashboard.css';

function DocumentsManager() {
  const [documents, setDocuments] = useState([]);
  const [activeTab, setActiveTab] = useState('upload'); // upload, url, text, query

  // Form states
  const [file, setFile] = useState(null);
  const [fileTitle, setFileTitle] = useState('');
  const [webUrl, setWebUrl] = useState('');
  const [urlTitle, setUrlTitle] = useState('');
  const [textTitle, setTextTitle] = useState('');
  const [textContent, setTextContent] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [statusMsg, setStatusMsg] = useState(null);

  // Test Query state
  const [testQuery, setTestQuery] = useState('');
  const [queryResult, setQueryResult] = useState(null);
  const [querying, setQuerying] = useState(false);

  const fetchDocuments = async () => {
    try {
      const resp = await api.get('/documents');
      setDocuments(resp.data);
    } catch (err) {
      console.error('Failed to load documents', err);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const handleFileUpload = async (e) => {
    e.preventDefault();
    if (!file) return;
    setSubmitting(true);
    setStatusMsg(null);

    const formData = new FormData();
    formData.append('file', file);
    if (fileTitle) formData.append('title', fileTitle);

    try {
      await api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      setStatusMsg({ type: 'success', text: `Document '${file.name}' parsed and indexed successfully.` });
      setFile(null);
      setFileTitle('');
      fetchDocuments();
    } catch (err) {
      setStatusMsg({ type: 'error', text: err.response?.data?.detail || 'Upload failed.' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleUrlIngest = async (e) => {
    e.preventDefault();
    if (!webUrl) return;
    setSubmitting(true);
    setStatusMsg(null);

    try {
      const resp = await api.post('/documents/url', { url: webUrl, title: urlTitle || undefined });
      setStatusMsg({
        type: 'success',
        text: `Website crawled and indexed successfully (${resp.data.chunk_count} semantic chunk(s) created).`
      });
      setWebUrl('');
      setUrlTitle('');
      fetchDocuments();
    } catch (err) {
      setStatusMsg({ type: 'error', text: err.response?.data?.detail || 'URL ingestion failed.' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleTextIngest = async (e) => {
    e.preventDefault();
    if (!textTitle || !textContent) return;
    setSubmitting(true);
    setStatusMsg(null);

    try {
      await api.post('/documents/text', { title: textTitle, content: textContent });
      setStatusMsg({ type: 'success', text: `Manual FAQ policy chunked and stored in vector index.` });
      setTextTitle('');
      setTextContent('');
      fetchDocuments();
    } catch (err) {
      setStatusMsg({ type: 'error', text: err.response?.data?.detail || 'Policy ingestion failed.' });
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (docId) => {
    if (!window.confirm('Delete this document and all associated vector chunks?')) return;
    try {
      await api.delete(`/documents/${docId}`);
      setDocuments(prev => prev.filter(d => d.id !== docId));
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete document.');
    }
  };

  const handleTestQuery = async (e) => {
    e.preventDefault();
    if (!testQuery) return;
    setQuerying(true);
    setQueryResult(null);

    try {
      const resp = await api.post('/documents/query', { query: testQuery });
      setQueryResult(resp.data);
    } catch (err) {
      alert(err.response?.data?.detail || 'Query test failed.');
    } finally {
      setQuerying(false);
    }
  };

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '28px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 6px 0' }}>
            Knowledge Base & Document Ingestion
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
            Upload PDFs, CSVs, DOCX, or crawl store URLs. All data is partitioned under strict tenant isolation.
          </p>
        </div>
      </div>

      {statusMsg && (
        <div style={{
          background: statusMsg.type === 'success' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(239, 68, 68, 0.15)',
          border: `1px solid ${statusMsg.type === 'success' ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`,
          color: statusMsg.type === 'success' ? '#34d399' : '#fca5a5',
          padding: '12px 16px',
          borderRadius: '8px',
          marginBottom: '20px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          {statusMsg.type === 'success' ? <CheckCircle size={18} /> : <AlertCircle size={18} />}
          <span>{statusMsg.text}</span>
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '20px' }}>
        <button
          onClick={() => setActiveTab('upload')}
          style={{
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'upload' ? '#4F46E5' : '#1e293b',
            color: 'white',
            cursor: 'pointer',
            fontSize: '13px',
            fontWeight: 500,
            display: 'flex',
            alignItems: 'center',
            gap: '6px'
          }}
        >
          <Upload size={15} />
          <span>Upload File (.pdf, .csv, .docx)</span>
        </button>

        <button
          onClick={() => setActiveTab('url')}
          style={{
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'url' ? '#4F46E5' : '#1e293b',
            color: 'white',
            cursor: 'pointer',
            fontSize: '13px',
            fontWeight: 500,
            display: 'flex',
            alignItems: 'center',
            gap: '6px'
          }}
        >
          <Globe size={15} />
          <span>Crawl Store URL</span>
        </button>

        <button
          onClick={() => setActiveTab('text')}
          style={{
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'text' ? '#4F46E5' : '#1e293b',
            color: 'white',
            cursor: 'pointer',
            fontSize: '13px',
            fontWeight: 500,
            display: 'flex',
            alignItems: 'center',
            gap: '6px'
          }}
        >
          <PlusCircle size={15} />
          <span>Manual Policy Text</span>
        </button>

        <button
          onClick={() => setActiveTab('query')}
          style={{
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'query' ? '#4F46E5' : '#1e293b',
            color: 'white',
            cursor: 'pointer',
            fontSize: '13px',
            fontWeight: 500,
            display: 'flex',
            alignItems: 'center',
            gap: '6px'
          }}
        >
          <Search size={15} />
          <span>Test Zero-Hallucination Query</span>
        </button>
      </div>

      {/* Ingestion Panels */}
      <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '24px', marginBottom: '32px' }}>
        {activeTab === 'upload' && (
          <form onSubmit={handleFileUpload}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', marginBottom: '16px' }}>
              <div className="form-group" style={{ margin: 0 }}>
                <label>Select Document (.pdf, .csv, .docx, .txt)</label>
                <input
                  type="file"
                  required
                  accept=".pdf,.csv,.docx,.doc,.txt"
                  className="form-input"
                  onChange={(e) => setFile(e.target.files[0])}
                />
              </div>
              <div className="form-group" style={{ margin: 0 }}>
                <label>Custom Document Title (optional)</label>
                <input
                  type="text"
                  placeholder="e.g. 2026 Return Policy"
                  className="form-input"
                  value={fileTitle}
                  onChange={(e) => setFileTitle(e.target.value)}
                />
              </div>
            </div>
            <button type="submit" className="auth-btn-primary" style={{ width: 'auto', padding: '10px 24px' }} disabled={submitting}>
              {submitting ? 'Parsing & Indexing...' : 'Upload & Process Chunks'}
            </button>
          </form>
        )}

        {activeTab === 'url' && (
          <form onSubmit={handleUrlIngest}>
            <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '16px', marginBottom: '16px' }}>
              <div className="form-group" style={{ margin: 0 }}>
                <label>Public Web Page / Policy URL</label>
                <input
                  type="url"
                  required
                  placeholder="https://example.com/pages/shipping-faq"
                  className="form-input"
                  value={webUrl}
                  onChange={(e) => setWebUrl(e.target.value)}
                />
              </div>
              <div className="form-group" style={{ margin: 0 }}>
                <label>Custom Title (optional — auto-detected)</label>
                <input
                  type="text"
                  placeholder="e.g. Company Website & FAQs"
                  className="form-input"
                  value={urlTitle}
                  onChange={(e) => setUrlTitle(e.target.value)}
                />
              </div>
            </div>
            <button type="submit" className="auth-btn-primary" style={{ width: 'auto', padding: '10px 24px' }} disabled={submitting}>
              {submitting ? 'Crawling & Indexing...' : 'Crawl & Embed URL'}
            </button>
          </form>
        )}

        {activeTab === 'text' && (
          <form onSubmit={handleTextIngest}>
            <div className="form-group">
              <label>Policy or FAQ Title</label>
              <input
                type="text"
                required
                placeholder="e.g. Holiday Cancellation Rules"
                className="form-input"
                value={textTitle}
                onChange={(e) => setTextTitle(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label>Policy Content (Markdown supported)</label>
              <textarea
                rows={5}
                required
                placeholder="Type or paste verified business policy text..."
                className="form-input"
                value={textContent}
                onChange={(e) => setTextContent(e.target.value)}
              />
            </div>
            <button type="submit" className="auth-btn-primary" style={{ width: 'auto', padding: '10px 24px' }} disabled={submitting}>
              {submitting ? 'Chunking & Storing...' : 'Commit to Vector Memory'}
            </button>
          </form>
        )}

        {activeTab === 'query' && (
          <div>
            <form onSubmit={handleTestQuery} style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
              <input
                type="text"
                required
                placeholder="Ask any customer inquiry to test grounding threshold..."
                className="form-input"
                value={testQuery}
                onChange={(e) => setTestQuery(e.target.value)}
              />
              <button type="submit" className="auth-btn-primary" style={{ width: 'auto', padding: '10px 24px', whiteSpace: 'nowrap' }} disabled={querying}>
                {querying ? 'Verifying...' : 'Test Grounding'}
              </button>
            </form>

            {queryResult && (
              <div style={{
                background: '#090d16',
                border: `1px solid ${queryResult.is_grounded ? '#10b981' : '#f59e0b'}`,
                borderRadius: '10px',
                padding: '18px'
              }}>
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
                  <span style={{
                    fontSize: '12px',
                    fontWeight: 600,
                    textTransform: 'uppercase',
                    color: queryResult.is_grounded ? '#34d399' : '#fbbf24',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}>
                    {queryResult.is_grounded ? <ShieldCheck size={16} /> : <AlertCircle size={16} />}
                    {queryResult.is_grounded ? 'Verified Grounded Evidence' : 'Zero-Hallucination Fallback Triggered'}
                  </span>
                  <span style={{ fontSize: '12px', color: '#818cf8' }}>
                    Confidence Score: {queryResult.confidence_score}
                  </span>
                </div>
                <div style={{ fontSize: '14px', color: '#f8fafc', lineHeight: 1.5, whiteSpace: 'pre-wrap' }}>
                  {queryResult.response_text}
                </div>
                {queryResult.evidence_citations?.length > 0 && (
                  <div style={{ marginTop: '12px', fontSize: '11px', color: '#64748b' }}>
                    Verified Chunk Citations: {queryResult.evidence_citations.join(', ')}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Documents Table */}
      <div>
        <h2 style={{ fontSize: '18px', fontWeight: 600, marginBottom: '14px' }}>
          Ingested Documents ({documents.length})
        </h2>
        {documents.length === 0 ? (
          <div style={{
            background: '#0f1626',
            border: '1px solid rgba(255,255,255,0.07)',
            borderRadius: '14px',
            padding: '36px',
            textAlign: 'center',
            color: '#64748b'
          }}>
            No documents uploaded yet. Add a policy or URL above to begin indexing.
          </div>
        ) : (
          <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13.5px' }}>
              <thead>
                <tr style={{ borderBottom: '1px solid rgba(255,255,255,0.08)', background: 'rgba(255,255,255,0.02)', color: '#94a3b8' }}>
                  <th style={{ padding: '14px 18px' }}>Title & Format</th>
                  <th style={{ padding: '14px 18px' }}>Content Hash</th>
                  <th style={{ padding: '14px 18px' }}>Chunks</th>
                  <th style={{ padding: '14px 18px' }}>Status</th>
                  <th style={{ padding: '14px 18px', textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {documents.map((doc) => (
                  <tr key={doc.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.04)' }}>
                    <td style={{ padding: '14px 18px', display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <FileText size={18} color="#818CF8" />
                      <div>
                        <div style={{ fontWeight: 500, color: '#f8fafc' }}>{doc.title}</div>
                        <div style={{ fontSize: '11px', color: '#64748b' }}>{doc.source_type}</div>
                      </div>
                    </td>
                    <td style={{ padding: '14px 18px', fontFamily: 'monospace', fontSize: '12px', color: '#94a3b8' }}>
                      {doc.content_hash.slice(0, 14)}...
                    </td>
                    <td style={{ padding: '14px 18px', color: '#38bdf8', fontWeight: 600 }}>
                      {doc.chunk_count} chunks
                    </td>
                    <td style={{ padding: '14px 18px' }}>
                      <span style={{
                        background: 'rgba(16, 185, 129, 0.15)',
                        color: '#34d399',
                        padding: '3px 8px',
                        borderRadius: '12px',
                        fontSize: '11px',
                        fontWeight: 500
                      }}>
                        {doc.status}
                      </span>
                    </td>
                    <td style={{ padding: '14px 18px', textAlign: 'right' }}>
                      <button
                        onClick={() => handleDelete(doc.id)}
                        style={{
                          background: 'none',
                          border: 'none',
                          color: '#ef4444',
                          cursor: 'pointer',
                          padding: '4px'
                        }}
                        title="Delete Document & Chunks"
                      >
                        <Trash2 size={16} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export default DocumentsManager;
