import React, { useState, useEffect, useCallback } from 'react';
import { Inbox, AlertTriangle, Send, CheckCircle } from 'lucide-react';
import api from '../services/api';
import './Dashboard.css';

function SupportInbox() {
  const [conversations, setConversations] = useState([]);
  const [selectedConvId, setSelectedConvId] = useState(null);
  const [transcriptData, setTranscriptData] = useState(null);
  const [humanReply, setHumanReply] = useState('');
  const [sending, setSending] = useState(false);
  const [resolving, setResolving] = useState(false);
  const [activeTab, setActiveTab] = useState('pending_human'); // pending_human, all

  const fetchConversations = useCallback(async () => {
    try {
      const resp = await api.get('/chat/conversations');
      setConversations(resp.data);
      if (resp.data.length > 0 && !selectedConvId) {
        setSelectedConvId(resp.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load conversations', err);
    }
  }, [selectedConvId]);

  useEffect(() => {
    fetchConversations();
    const interval = setInterval(fetchConversations, 10000);
    return () => clearInterval(interval);
  }, [fetchConversations]);

  useEffect(() => {
    if (!selectedConvId) return;
    const fetchTranscript = async () => {
      try {
        const resp = await api.get(`/chat/conversations/${selectedConvId}`);
        setTranscriptData(resp.data);
      } catch (err) {
        console.error('Failed to load transcript', err);
      }
    };
    fetchTranscript();
  }, [selectedConvId]);

  const handleSendReply = async (e) => {
    e.preventDefault();
    if (!humanReply.trim() || sending || !selectedConvId) return;
    setSending(true);

    try {
      await api.post(`/chat/conversations/${selectedConvId}/reply`, {
        message_text: humanReply
      });
      setHumanReply('');
      // Refresh transcript and list
      const resp = await api.get(`/chat/conversations/${selectedConvId}`);
      setTranscriptData(resp.data);
      fetchConversations();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to dispatch human reply.');
    } finally {
      setSending(false);
    }
  };

  const handleResolveConversation = async () => {
    if (!selectedConvId || resolving) return;
    setResolving(true);
    try {
      await api.post(`/chat/conversations/${selectedConvId}/resolve`);
      const resp = await api.get(`/chat/conversations/${selectedConvId}`);
      setTranscriptData(resp.data);
      fetchConversations();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to resolve session.');
    } finally {
      setResolving(false);
    }
  };

  const filteredConversations = conversations.filter(c => {
    if (activeTab === 'pending_human') return c.session_status === 'pending_human';
    return true;
  });

  const pendingCount = conversations.filter(c => c.session_status === 'pending_human').length;

  return (
    <div>
      <div style={{ marginBottom: '24px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 6px 0' }}>
          Shared Human Support Inbox
        </h1>
        <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
          Take over escalated sessions with context-preserving 3-sentence automated handoff briefs.
        </p>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '10px', marginBottom: '20px' }}>
        <button
          onClick={() => setActiveTab('pending_human')}
          style={{
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'pending_human' ? '#4F46E5' : '#1e293b',
            color: 'white',
            cursor: 'pointer',
            fontSize: '13px',
            fontWeight: 500,
            display: 'flex',
            alignItems: 'center',
            gap: '6px'
          }}
        >
          <AlertTriangle size={14} color="#f59e0b" />
          <span>Pending Escalations ({pendingCount})</span>
        </button>

        <button
          onClick={() => setActiveTab('all')}
          style={{
            padding: '8px 16px',
            borderRadius: '8px',
            border: 'none',
            background: activeTab === 'all' ? '#4F46E5' : '#1e293b',
            color: 'white',
            cursor: 'pointer',
            fontSize: '13px',
            fontWeight: 500
          }}
        >
          All Sessions ({conversations.length})
        </button>
      </div>

      {filteredConversations.length === 0 ? (
        <div style={{
          background: '#0f1626',
          border: '1px solid rgba(255,255,255,0.07)',
          borderRadius: '14px',
          padding: '48px 24px',
          textAlign: 'center',
          color: '#94a3b8'
        }}>
          <Inbox size={40} color="#475569" style={{ marginBottom: '16px' }} />
          <h3 style={{ fontSize: '16px', color: '#f1f5f9', margin: '0 0 8px 0' }}>
            Queue is Clear
          </h3>
          <p style={{ maxWidth: '420px', margin: '0 auto', fontSize: '13.5px', lineHeight: 1.5 }}>
            No customer inquiries are currently flagged for human escalation. When a session triggers frustration or low confidence, it appears here instantly with an automated AI handoff brief.
          </p>
        </div>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: '320px 1fr', gap: '20px', height: '620px' }}>
          {/* Conversation List */}
          <div style={{
            background: '#0f1626',
            border: '1px solid rgba(255,255,255,0.07)',
            borderRadius: '14px',
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column'
          }}>
            {filteredConversations.map(c => (
              <div
                key={c.id}
                onClick={() => setSelectedConvId(c.id)}
                style={{
                  padding: '14px 16px',
                  borderBottom: '1px solid rgba(255,255,255,0.05)',
                  cursor: 'pointer',
                  background: selectedConvId === c.id ? 'rgba(99, 102, 241, 0.15)' : 'transparent',
                  borderLeft: selectedConvId === c.id ? '3px solid #6366f1' : '3px solid transparent'
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span style={{ fontWeight: 600, fontSize: '13.5px', color: '#f8fafc' }}>
                    {c.customer_identifier || 'Customer'}
                  </span>
                  <span style={{
                    fontSize: '11px',
                    padding: '2px 6px',
                    borderRadius: '4px',
                    background: c.session_status === 'pending_human' ? 'rgba(245, 158, 11, 0.2)' : 'rgba(16, 185, 129, 0.15)',
                    color: c.session_status === 'pending_human' ? '#fbbf24' : '#34d399'
                  }}>
                    {c.session_status}
                  </span>
                </div>
                <div style={{ fontSize: '12px', color: '#94a3b8', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                  {c.last_message || 'No messages'}
                </div>
              </div>
            ))}
          </div>

          {/* Transcript & Escalation Brief Area */}
          {transcriptData ? (
            <div style={{
              background: '#0f1626',
              border: '1px solid rgba(255,255,255,0.07)',
              borderRadius: '14px',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden'
            }}>
              {/* Session Control Header */}
              <div style={{
                padding: '12px 18px',
                background: '#131b2e',
                borderBottom: '1px solid rgba(255,255,255,0.06)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center'
              }}>
                <div>
                  <span style={{ fontWeight: 600, color: '#f8fafc', fontSize: '14px' }}>
                    {transcriptData.conversation.customer_identifier || 'Customer'}
                  </span>
                  <span style={{
                    marginLeft: '10px',
                    fontSize: '11.5px',
                    padding: '2px 8px',
                    borderRadius: '12px',
                    background: transcriptData.conversation.session_status === 'resolved' ? 'rgba(16, 185, 129, 0.2)' : 'rgba(245, 158, 11, 0.2)',
                    color: transcriptData.conversation.session_status === 'resolved' ? '#34d399' : '#fbbf24'
                  }}>
                    {transcriptData.conversation.session_status}
                  </span>
                </div>
                {transcriptData.conversation.session_status !== 'resolved' && (
                  <button
                    onClick={handleResolveConversation}
                    disabled={resolving}
                    style={{
                      background: 'rgba(16, 185, 129, 0.15)',
                      color: '#34d399',
                      border: '1px solid rgba(16, 185, 129, 0.3)',
                      borderRadius: '6px',
                      padding: '5px 12px',
                      fontSize: '12px',
                      fontWeight: 600,
                      cursor: 'pointer',
                      display: 'flex',
                      alignItems: 'center',
                      gap: '5px'
                    }}
                  >
                    <CheckCircle size={13} />
                    <span>{resolving ? 'Resolving...' : 'Mark Resolved'}</span>
                  </button>
                )}
              </div>

              {/* Top Escalation Brief Banner */}
              {transcriptData.conversation.summary && (
                <div style={{
                  background: 'rgba(245, 158, 11, 0.12)',
                  borderBottom: '1px solid rgba(245, 158, 11, 0.25)',
                  padding: '12px 18px',
                  color: '#fbbf24',
                  fontSize: '12.5px'
                }}>
                  <div style={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '2px' }}>
                    <AlertTriangle size={14} />
                    <span>Automated AI Situation Summary & Handoff Brief</span>
                  </div>
                  <div style={{ color: '#fef3c7', lineHeight: 1.4 }}>
                    {transcriptData.conversation.summary}
                  </div>
                </div>
              )}

              {/* Transcript */}
              <div style={{ flex: 1, padding: '20px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '12px' }}>
                {transcriptData.messages.map((m, idx) => (
                  <div
                    key={idx}
                    style={{
                      alignSelf: m.sender_type === 'customer' ? 'flex-start' : m.sender_type === 'human_agent' ? 'flex-end' : 'flex-start',
                      maxWidth: '75%'
                    }}
                  >
                    <div style={{
                      fontSize: '11px',
                      color: '#64748b',
                      marginBottom: '3px',
                      textAlign: m.sender_type === 'human_agent' ? 'right' : 'left'
                    }}>
                      {m.sender_type === 'customer' ? 'Customer' : m.sender_type === 'human_agent' ? 'Human Agent (You)' : 'AI Digital Worker'}
                    </div>
                    <div style={{
                      background: m.sender_type === 'human_agent' ? '#10b981' : m.sender_type === 'customer' ? '#1e293b' : '#131b2e',
                      color: '#ffffff',
                      padding: '10px 14px',
                      borderRadius: '12px',
                      fontSize: '13.5px',
                      lineHeight: 1.45,
                      border: m.sender_type === 'ai' ? '1px solid rgba(255,255,255,0.06)' : 'none'
                    }}>
                      {m.message_text}
                    </div>
                  </div>
                ))}
              </div>

              {/* Human Agent Reply Form */}
              <form onSubmit={handleSendReply} style={{ padding: '14px', background: '#131b2e', borderTop: '1px solid rgba(255,255,255,0.06)', display: 'flex', gap: '10px' }}>
                <input
                  type="text"
                  placeholder="Type verified human agent response to resolve escalation..."
                  value={humanReply}
                  onChange={(e) => setHumanReply(e.target.value)}
                  className="form-input"
                  style={{ margin: 0 }}
                />
                <button
                  type="submit"
                  disabled={sending}
                  style={{
                    background: '#10b981',
                    color: 'white',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '0 20px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px'
                  }}
                >
                  <Send size={15} />
                  <span>Send</span>
                </button>
              </form>
            </div>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#64748b' }}>
              Select a session on the left to view transcript.
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default SupportInbox;
