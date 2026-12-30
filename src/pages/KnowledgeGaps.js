import React, { useState, useEffect } from 'react';
import { HelpCircle, CheckCircle, Clock, BookOpen, Send, X, AlertCircle } from 'lucide-react';
import api from '../services/api';
import './Dashboard.css';

function KnowledgeGaps() {
  const [gaps, setGaps] = useState([]);
  const [stats, setStats] = useState({ total: 0, backlog: 0, published: 0 });
  const [loading, setLoading] = useState(true);
  const [selectedGap, setSelectedGap] = useState(null);
  const [faqAnswer, setFaqAnswer] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [toastMessage, setToastMessage] = useState(null);

  const fetchGaps = async () => {
    try {
      const [gapsResp, statsResp] = await Promise.all([
        api.get('/knowledge/gaps'),
        api.get('/knowledge/stats')
      ]);
      setGaps(gapsResp.data);
      setStats(statsResp.data);
    } catch (err) {
      console.error('Failed to load knowledge gaps', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchGaps();
  }, []);

  const handleOpenApproveModal = (gap) => {
    setSelectedGap(gap);
    setFaqAnswer(gap.human_approved_answer || '');
  };

  const handleCloseModal = () => {
    setSelectedGap(null);
    setFaqAnswer('');
  };

  const handleApproveAndIndex = async (e) => {
    e.preventDefault();
    if (!faqAnswer.trim() || submitting || !selectedGap) return;

    setSubmitting(true);
    try {
      const resp = await api.post(`/knowledge/gaps/${selectedGap.id}/approve`, {
        human_approved_answer: faqAnswer.trim()
      });

      setToastMessage({
        type: 'success',
        text: `Success: Answer indexed into vector memory (${resp.data.chunks_indexed} chunks). Zero-hallucination gap closed!`
      });

      handleCloseModal();
      fetchGaps();
      setTimeout(() => setToastMessage(null), 4000);
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to approve and index FAQ.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: '24px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 6px 0' }}>
          Knowledge Gap Harvest
        </h1>
        <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
          Customer inquiries where vector similarity was below threshold. Approve verified answers to instantly chunk and index them into vector memory.
        </p>
      </div>

      {/* Toast Alert */}
      {toastMessage && (
        <div style={{
          background: 'rgba(16, 185, 129, 0.15)',
          border: '1px solid rgba(16, 185, 129, 0.3)',
          color: '#34d399',
          padding: '12px 18px',
          borderRadius: '10px',
          marginBottom: '20px',
          fontSize: '13.5px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <CheckCircle size={18} />
          <span>{toastMessage.text}</span>
        </div>
      )}

      {/* Metric Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px', marginBottom: '28px' }}>
        <div className="stat-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '13px', color: '#94a3b8', fontWeight: 500 }}>Total Inquiries Harvested</span>
            <HelpCircle size={18} color="#6366f1" />
          </div>
          <div style={{ fontSize: '28px', fontWeight: 700, color: '#f8fafc', marginTop: '10px' }}>
            {stats.total}
          </div>
        </div>

        <div className="stat-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '13px', color: '#94a3b8', fontWeight: 500 }}>Pending Review (Backlog)</span>
            <Clock size={18} color="#f59e0b" />
          </div>
          <div style={{ fontSize: '28px', fontWeight: 700, color: '#fbbf24', marginTop: '10px' }}>
            {stats.backlog}
          </div>
        </div>

        <div className="stat-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <span style={{ fontSize: '13px', color: '#94a3b8', fontWeight: 500 }}>Published to Vector Memory</span>
            <CheckCircle size={18} color="#10b981" />
          </div>
          <div style={{ fontSize: '28px', fontWeight: 700, color: '#34d399', marginTop: '10px' }}>
            {stats.published}
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      {loading ? (
        <div style={{ textAlign: 'center', padding: '60px', color: '#94a3b8' }}>Loading harvested gaps...</div>
      ) : gaps.length === 0 ? (
        <div style={{
          background: '#0f1626',
          border: '1px solid rgba(255,255,255,0.07)',
          borderRadius: '14px',
          padding: '48px 24px',
          textAlign: 'center',
          color: '#94a3b8'
        }}>
          <HelpCircle size={40} color="#475569" style={{ marginBottom: '16px' }} />
          <h3 style={{ fontSize: '16px', color: '#f1f5f9', margin: '0 0 8px 0' }}>
            Zero Knowledge Gaps Detected
          </h3>
          <p style={{ maxWidth: '440px', margin: '0 auto', fontSize: '13.5px', lineHeight: 1.5 }}>
            Whenever a customer asks a question that lacks sufficient grounded evidence in your current docs, the zero-hallucination engine logs it here automatically for one-click FAQ publishing.
          </p>
        </div>
      ) : (
        <div style={{
          background: '#0f1626',
          border: '1px solid rgba(255,255,255,0.08)',
          borderRadius: '14px',
          overflow: 'hidden'
        }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13.5px' }}>
            <thead>
              <tr style={{ background: '#131c2e', borderBottom: '1px solid rgba(255,255,255,0.08)', color: '#94a3b8' }}>
                <th style={{ padding: '14px 18px' }}>Unanswered Customer Inquiry</th>
                <th style={{ padding: '14px 18px' }}>Status</th>
                <th style={{ padding: '14px 18px' }}>Customer Identifier</th>
                <th style={{ padding: '14px 18px' }}>Logged At</th>
                <th style={{ padding: '14px 18px', textAlign: 'right' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {gaps.map((gap) => (
                <tr key={gap.id} style={{ borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
                  <td style={{ padding: '14px 18px', maxWidth: '380px', color: '#f1f5f9', fontWeight: 500 }}>
                    "{gap.unanswered_question}"
                  </td>
                  <td style={{ padding: '14px 18px' }}>
                    <span style={{
                      padding: '4px 10px',
                      borderRadius: '20px',
                      fontSize: '11px',
                      fontWeight: 600,
                      background: gap.assigned_status === 'published' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(245, 158, 11, 0.15)',
                      color: gap.assigned_status === 'published' ? '#34d399' : '#fbbf24',
                      border: gap.assigned_status === 'published' ? '1px solid rgba(16, 185, 129, 0.3)' : '1px solid rgba(245, 158, 11, 0.3)'
                    }}>
                      {gap.assigned_status === 'published' ? 'Published to Vector DB' : 'Pending Review'}
                    </span>
                  </td>
                  <td style={{ padding: '14px 18px', color: '#94a3b8' }}>
                    {gap.customer_identifier || 'web_customer'}
                  </td>
                  <td style={{ padding: '14px 18px', color: '#64748b', fontSize: '12.5px' }}>
                    {gap.created_at ? new Date(gap.created_at).toLocaleString() : 'Recent'}
                  </td>
                  <td style={{ padding: '14px 18px', textAlign: 'right' }}>
                    <button
                      onClick={() => handleOpenApproveModal(gap)}
                      style={{
                        background: gap.assigned_status === 'published' ? '#1e293b' : '#4F46E5',
                        color: 'white',
                        border: 'none',
                        borderRadius: '6px',
                        padding: '6px 14px',
                        fontSize: '12px',
                        fontWeight: 600,
                        cursor: 'pointer',
                        display: 'inline-flex',
                        alignItems: 'center',
                        gap: '5px'
                      }}
                    >
                      <BookOpen size={13} />
                      <span>{gap.assigned_status === 'published' ? 'Edit FAQ' : 'Approve as FAQ'}</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Modal: Approve as FAQ & Index into Vector Store */}
      {selectedGap && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'rgba(0, 0, 0, 0.75)',
          backdropFilter: 'blur(4px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 1000,
          padding: '20px'
        }}>
          <div style={{
            background: '#0f172a',
            border: '1px solid rgba(255,255,255,0.12)',
            borderRadius: '16px',
            width: '100%',
            maxWidth: '560px',
            overflow: 'hidden',
            boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.5)'
          }}>
            <div style={{
              padding: '18px 24px',
              borderBottom: '1px solid rgba(255,255,255,0.08)',
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <BookOpen size={18} color="#6366f1" />
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, color: '#f8fafc' }}>
                  Approve as Verified FAQ
                </h3>
              </div>
              <button
                onClick={handleCloseModal}
                style={{ background: 'transparent', border: 'none', color: '#94a3b8', cursor: 'pointer' }}
              >
                <X size={18} />
              </button>
            </div>

            <form onSubmit={handleApproveAndIndex} style={{ padding: '24px' }}>
              <div style={{ marginBottom: '16px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>
                  CUSTOMER QUERY (UNANSWERED)
                </label>
                <div style={{
                  background: '#1e293b',
                  padding: '12px 14px',
                  borderRadius: '8px',
                  color: '#f8fafc',
                  fontSize: '13.5px',
                  border: '1px solid rgba(255,255,255,0.06)'
                }}>
                  "{selectedGap.unanswered_question}"
                </div>
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#94a3b8', marginBottom: '6px' }}>
                  VERIFIED HUMAN AGENT ANSWER
                </label>
                <textarea
                  rows={5}
                  value={faqAnswer}
                  onChange={(e) => setFaqAnswer(e.target.value)}
                  placeholder="Enter the official, verified policy answer. This text will be chunked and indexed into the tenant vector store..."
                  className="form-input"
                  style={{ width: '100%', resize: 'vertical', fontSize: '13.5px', lineHeight: 1.5 }}
                  required
                />
              </div>

              <div style={{
                background: 'rgba(99, 102, 241, 0.08)',
                border: '1px solid rgba(99, 102, 241, 0.2)',
                borderRadius: '8px',
                padding: '12px',
                marginBottom: '20px',
                display: 'flex',
                gap: '10px',
                alignItems: 'center'
              }}>
                <AlertCircle size={18} color="#818cf8" />
                <span style={{ fontSize: '12px', color: '#c7d2fe' }}>
                  Upon clicking "Publish & Index", this answer will be embedded using Google AI and indexed into your isolated vector database. Future questions on this topic will be answered immediately.
                </span>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  onClick={handleCloseModal}
                  style={{
                    background: '#1e293b',
                    color: '#94a3b8',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '8px 16px',
                    fontSize: '13px',
                    fontWeight: 500,
                    cursor: 'pointer'
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting || !faqAnswer.trim()}
                  style={{
                    background: '#4F46E5',
                    color: 'white',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '8px 20px',
                    fontSize: '13px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  <Send size={14} />
                  <span>{submitting ? 'Indexing Vectors...' : 'Publish & Index FAQ'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default KnowledgeGaps;
