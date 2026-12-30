import React, { useState, useEffect, useRef } from 'react';
import { 
  Bot, 
  Send, 
  ShieldCheck, 
  AlertTriangle, 
  Sparkles, 
  RotateCcw
} from 'lucide-react';
import api from '../services/api';
import './Dashboard.css';

// High-contrast text color helper for customized brand accent colors
function getContrastColor(hexColor) {
  if (!hexColor || !hexColor.startsWith('#') || hexColor.length !== 7) return '#ffffff';
  const r = parseInt(hexColor.substring(1, 3), 16);
  const g = parseInt(hexColor.substring(3, 5), 16);
  const b = parseInt(hexColor.substring(5, 7), 16);
  const yiq = (r * 299 + g * 587 + b * 114) / 1000;
  return yiq >= 150 ? '#0f172a' : '#ffffff';
}

function LiveChatSimulator() {
  const [employee, setEmployee] = useState(null);
  const [messages, setMessages] = useState([
    {
      sender_type: 'ai',
      message_text: 'Hello! I am your AI Customer Support specialist. Ask me anything about your policies, track an order (e.g. #ORD-1084), or test human escalation!',
      confidence_score: 1.0,
      evidence_citations: []
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [lastDiagnostics, setLastDiagnostics] = useState(null);
  const messagesEndRef = useRef(null);

  // Load tenant's customized AI Employee profile and branding on mount
  useEffect(() => {
    const fetchConfig = async () => {
      try {
        const resp = await api.get('/chat/config');
        setEmployee(resp.data);
        if (resp.data.greeting_message) {
          setMessages([
            {
              sender_type: 'ai',
              message_text: resp.data.greeting_message,
              confidence_score: 1.0,
              evidence_citations: []
            }
          ]);
        }
      } catch (err) {
        console.error('Failed to load employee config for simulator', err);
      }
    };
    fetchConfig();
  }, []);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSend = async (e) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    // Add user message
    const userMsg = {
      sender_type: 'customer',
      message_text: text
    };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const resp = await api.post('/chat/message', {
        message: text,
        conversation_id: conversationId,
        customer_identifier: 'dashboard_admin_sim'
      });

      const data = resp.data;
      setConversationId(data.conversation_id);
      setLastDiagnostics(data);

      setMessages(prev => [
        ...prev,
        {
          sender_type: 'ai',
          message_text: data.reply_text,
          confidence_score: data.confidence_score,
          evidence_citations: data.evidence_citations,
          escalated: data.escalated,
          escalation_brief: data.escalation_brief
        }
      ]);
    } catch (err) {
      setMessages(prev => [
        ...prev,
        {
          sender_type: 'ai',
          message_text: 'Error processing request through ORVAN pipeline. Please check backend connection.',
          error: true
        }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setConversationId(null);
    setLastDiagnostics(null);
    setMessages([
      {
        sender_type: 'ai',
        message_text: employee?.greeting_message || 'Session reset. Ready for a new customer interaction test!',
        confidence_score: 1.0,
        evidence_citations: []
      }
    ]);
  };

  const accentColor = employee?.widget_color_hex || '#4F46E5';
  const contrastColor = getContrastColor(accentColor);

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '24px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 6px 0' }}>
            ORVAN 5-Stage Live Simulator
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
            Test intent parsing, vector RAG grounding, tool execution, and persona tone in real-time.
          </p>
        </div>
        <button
          onClick={handleReset}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            background: 'transparent',
            border: '1px solid rgba(255,255,255,0.1)',
            borderRadius: '8px',
            color: '#94a3b8',
            padding: '8px 14px',
            fontSize: '13px',
            cursor: 'pointer'
          }}
        >
          <RotateCcw size={15} />
          <span>New Session</span>
        </button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 340px', gap: '24px' }}>
        {/* Chat Console */}
        <div style={{
          background: '#0f1626',
          border: '1px solid rgba(255,255,255,0.07)',
          borderRadius: '16px',
          display: 'flex',
          flexDirection: 'column',
          height: '620px',
          overflow: 'hidden'
        }}>
          {/* Header */}
          <div style={{
            background: '#131b2e',
            padding: '14px 20px',
            borderBottom: '1px solid rgba(255,255,255,0.06)',
            borderTop: `3px solid ${accentColor}`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div style={{ background: accentColor, width: '32px', height: '32px', borderRadius: '50%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Bot size={17} color={contrastColor} />
              </div>
              <div>
                <div style={{ fontSize: '14px', fontWeight: 600 }}>{employee?.name || 'Active AI Employee'}</div>
                <div style={{ fontSize: '11px', color: '#10b981' }}>● {employee?.role_title || '5-Stage Pipeline Armed'}</div>
              </div>
            </div>
            {conversationId && (
              <code style={{ fontSize: '11px', color: '#818cf8', background: '#090d16', padding: '3px 8px', borderRadius: '4px' }}>
                {conversationId}
              </code>
            )}
          </div>

          {/* Transcript Scroll Area */}
          <div style={{ flex: 1, padding: '20px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '14px' }}>
            {messages.map((m, idx) => (
              <div
                key={idx}
                style={{
                  alignSelf: m.sender_type === 'customer' ? 'flex-end' : 'flex-start',
                  maxWidth: '80%'
                }}
              >
                <div style={{
                  background: m.sender_type === 'customer' ? accentColor : '#1e293b',
                  color: m.sender_type === 'customer' ? contrastColor : '#ffffff',
                  padding: '12px 16px',
                  borderRadius: '14px',
                  fontSize: '14px',
                  lineHeight: 1.5,
                  border: m.error ? '1px solid #ef4444' : m.escalated ? '1px solid #f59e0b' : '1px solid rgba(255,255,255,0.06)'
                }}>
                  {m.message_text}
                </div>

                {/* Evidence citations badge */}
                {m.evidence_citations?.length > 0 && (
                  <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <ShieldCheck size={12} color="#10b981" />
                    <span>Cited {m.evidence_citations.length} verified policy chunk(s)</span>
                  </div>
                )}

                {/* Escalation note */}
                {m.escalated && (
                  <div style={{
                    marginTop: '6px',
                    background: 'rgba(245, 158, 11, 0.1)',
                    border: '1px solid rgba(245, 158, 11, 0.25)',
                    padding: '8px 10px',
                    borderRadius: '8px',
                    fontSize: '11.5px',
                    color: '#fbbf24'
                  }}>
                    <div style={{ fontWeight: 600, marginBottom: '2px', display: 'flex', alignItems: 'center', gap: '4px' }}>
                      <AlertTriangle size={13} />
                      <span>Handoff Brief Generated for Human Queue:</span>
                    </div>
                    <div>{m.escalation_brief}</div>
                  </div>
                )}
              </div>
            ))}
            {loading && (
              <div style={{ alignSelf: 'flex-start', color: '#94a3b8', fontSize: '13px', fontStyle: 'italic' }}>
                ORVAN Pipeline: Observing intent & verifying grounding...
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Box */}
          <form onSubmit={handleSend} style={{ padding: '14px', background: '#131b2e', borderTop: '1px solid rgba(255,255,255,0.06)', display: 'flex', gap: '10px' }}>
            <input
              type="text"
              placeholder="Test query (e.g. 'What is return policy?', 'Check order #1084', or 'I want a human!')"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              className="form-input"
              style={{ margin: 0 }}
            />
            <button
              type="submit"
              disabled={loading}
              style={{
                background: accentColor,
                color: contrastColor,
                border: 'none',
                borderRadius: '8px',
                padding: '0 18px',
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center'
              }}
            >
              <Send size={16} color={contrastColor} />
            </button>
          </form>
        </div>

        {/* Real-Time Pipeline Telemetry Sidebar */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '16px', padding: '20px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
              <Sparkles size={18} color="#818CF8" />
              <h3 style={{ margin: 0, fontSize: '15px', fontWeight: 600 }}>ORVAN Pipeline Telemetry</h3>
            </div>

            {lastDiagnostics ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '12px', fontSize: '13px' }}>
                <div>
                  <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase' }}>Grounding Status</div>
                  <div style={{ fontWeight: 600, color: lastDiagnostics.is_grounded ? '#34d399' : '#f59e0b', marginTop: '2px' }}>
                    {lastDiagnostics.is_grounded ? 'Grounded & Verified' : 'Zero-Hallucination Fallback'}
                  </div>
                </div>

                <div>
                  <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase' }}>Evidence Confidence</div>
                  <div style={{ fontWeight: 600, color: '#38bdf8', marginTop: '2px' }}>
                    {lastDiagnostics.confidence_score}
                  </div>
                </div>

                <div>
                  <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase' }}>Human Escalation</div>
                  <div style={{ fontWeight: 600, color: lastDiagnostics.escalated ? '#f59e0b' : '#94a3b8', marginTop: '2px' }}>
                    {lastDiagnostics.escalated ? 'Triggered (pending_human)' : 'Autonomous (ai_active)'}
                  </div>
                </div>

                <div style={{ height: '1px', background: 'rgba(255,255,255,0.06)', margin: '4px 0' }} />

                <div>
                  <div style={{ color: '#94a3b8', fontSize: '11px', textTransform: 'uppercase', marginBottom: '6px' }}>
                    Stage Latency Breakdown
                  </div>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '4px', fontSize: '12px', color: '#cbd5e1' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span>1. Observe:</span>
                      <code>{lastDiagnostics.stage_latencies_ms.observe} ms</code>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span>2. Reason:</span>
                      <code>{lastDiagnostics.stage_latencies_ms.reason} ms</code>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span>3. Verify:</span>
                      <code>{lastDiagnostics.stage_latencies_ms.verify} ms</code>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span>4. Act:</span>
                      <code>{lastDiagnostics.stage_latencies_ms.act} ms</code>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span>5. Navigate:</span>
                      <code>{lastDiagnostics.stage_latencies_ms.navigate} ms</code>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 600, color: '#818cf8', marginTop: '4px' }}>
                      <span>Total Latency:</span>
                      <code>{lastDiagnostics.stage_latencies_ms.total} ms</code>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div style={{ color: '#64748b', fontSize: '13px', lineHeight: 1.5 }}>
                Send a message in the chat console to observe live per-stage telemetry, confidence scores, and tool invocations.
              </div>
            )}
          </div>

          {/* Quick Prompts */}
          <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '16px', padding: '18px' }}>
            <div style={{ fontSize: '13px', fontWeight: 600, marginBottom: '10px', color: '#94a3b8' }}>Test Presets</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              <button
                onClick={() => setInput('What is your return and refund policy?')}
                style={{
                  background: '#131b2e',
                  border: '1px solid rgba(255,255,255,0.06)',
                  color: '#cbd5e1',
                  padding: '8px 10px',
                  borderRadius: '6px',
                  textAlign: 'left',
                  cursor: 'pointer',
                  fontSize: '12px'
                }}
              >
                🔍 Test Policy RAG Retrieval
              </button>
              <button
                onClick={() => setInput('Where is order #ORD-8821?')}
                style={{
                  background: '#131b2e',
                  border: '1px solid rgba(255,255,255,0.06)',
                  color: '#cbd5e1',
                  padding: '8px 10px',
                  borderRadius: '6px',
                  textAlign: 'left',
                  cursor: 'pointer',
                  fontSize: '12px'
                }}
              >
                📦 Test Deterministic Order Tool
              </button>
              <button
                onClick={() => setInput('I am furious! Talk to a manager right now!')}
                style={{
                  background: '#131b2e',
                  border: '1px solid rgba(255,255,255,0.06)',
                  color: '#cbd5e1',
                  padding: '8px 10px',
                  borderRadius: '6px',
                  textAlign: 'left',
                  cursor: 'pointer',
                  fontSize: '12px'
                }}
              >
                ⚠️ Test Frustration Escalation
              </button>
              <button
                onClick={() => setInput('Do you offer quantum hyperdrive teleportation?')}
                style={{
                  background: '#131b2e',
                  border: '1px solid rgba(255,255,255,0.06)',
                  color: '#cbd5e1',
                  padding: '8px 10px',
                  borderRadius: '6px',
                  textAlign: 'left',
                  cursor: 'pointer',
                  fontSize: '12px'
                }}
              >
                🛡️ Test Zero-Hallucination Fallback
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default LiveChatSimulator;
