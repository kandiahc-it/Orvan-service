import React, { useState, useEffect } from 'react';
import { Bot, Save, CheckCircle, RefreshCw, Send, MessageSquare } from 'lucide-react';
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

function AIEmployeeDesigner() {
  const [profile, setProfile] = useState({
    name: 'Support Specialist',
    role_title: 'Support Specialist',
    greeting_message: 'Hi! How can I help you today?',
    personality_style: 'professional',
    tone_balance: 0.5,
    response_depth: 'concise',
    empathy_level: 0.8,
    emoji_policy: 'occasional',
    brand_voice_prompt: 'Helpful, courteous, and strictly grounded in official policy.',
    widget_color_hex: '#4F46E5',
    is_active: true
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const resp = await api.get('/ai-employee');
        setProfile(resp.data);
      } catch (err) {
        console.error('Failed to load AI employee profile', err);
      } finally {
        setLoading(false);
      }
    };
    fetchProfile();
  }, []);

  const handleChange = (field, value) => {
    setProfile(prev => ({ ...prev, [field]: value }));
    setSavedSuccess(false);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    try {
      const resp = await api.put('/ai-employee', profile);
      setProfile(resp.data);
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update AI Employee profile.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div style={{ color: '#94a3b8' }}>Loading AI Employee Profile...</div>;
  }

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '28px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 6px 0' }}>
            AI Employee Identity Designer
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
            Configure identity, tone parameters, empathy level, and visual appearance.
          </p>
        </div>
        <button
          onClick={handleSave}
          disabled={saving}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: '#4F46E5',
            color: 'white',
            padding: '10px 20px',
            borderRadius: '8px',
            border: 'none',
            fontSize: '13.5px',
            fontWeight: 600,
            cursor: 'pointer'
          }}
        >
          {saving ? <RefreshCw size={16} className="spin" /> : <Save size={16} />}
          <span>{saving ? 'Saving...' : 'Save Configuration'}</span>
        </button>
      </div>

      {savedSuccess && (
        <div style={{
          background: 'rgba(16, 185, 129, 0.15)',
          border: '1px solid rgba(16, 185, 129, 0.3)',
          color: '#34d399',
          padding: '12px 16px',
          borderRadius: '8px',
          marginBottom: '20px',
          display: 'flex',
          alignItems: 'center',
          gap: '8px'
        }}>
          <CheckCircle size={18} />
          <span>Profile configuration saved and deployed immediately to live chat sessions.</span>
        </div>
      )}

      {error && <div className="auth-error">{error}</div>}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 380px', gap: '28px' }}>
        {/* Settings Form */}
        <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '28px' }}>
          <form onSubmit={handleSave}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '20px' }}>
              <div className="form-group" style={{ margin: 0 }}>
                <label>Employee Name</label>
                <input
                  type="text"
                  className="form-input"
                  value={profile.name}
                  onChange={(e) => handleChange('name', e.target.value)}
                />
              </div>
              <div className="form-group" style={{ margin: 0 }}>
                <label>Role Title</label>
                <input
                  type="text"
                  className="form-input"
                  value={profile.role_title}
                  onChange={(e) => handleChange('role_title', e.target.value)}
                />
              </div>
            </div>

            <div className="form-group">
              <label>Default Greeting Message</label>
              <input
                type="text"
                className="form-input"
                value={profile.greeting_message || ''}
                onChange={(e) => handleChange('greeting_message', e.target.value)}
              />
            </div>

            {/* Tone Balance Slider */}
            <div className="form-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                <label>Tone Balance: {profile.tone_balance <= 0.3 ? 'Casual' : profile.tone_balance >= 0.7 ? 'Formal' : 'Balanced'}</label>
                <span style={{ fontSize: '12px', color: '#818cf8' }}>{profile.tone_balance}</span>
              </div>
              <input
                type="range"
                min="0.0"
                max="1.0"
                step="0.05"
                style={{ width: '100%' }}
                value={profile.tone_balance}
                onChange={(e) => handleChange('tone_balance', parseFloat(e.target.value))}
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#64748b' }}>
                <span>0.0 (Warm & Casual)</span>
                <span>0.5 (Balanced)</span>
                <span>1.0 (Strictly Formal)</span>
              </div>
            </div>

            {/* Empathy Level Slider */}
            <div className="form-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '6px' }}>
                <label>Empathy Level</label>
                <span style={{ fontSize: '12px', color: '#818cf8' }}>{profile.empathy_level}</span>
              </div>
              <input
                type="range"
                min="0.0"
                max="1.0"
                step="0.05"
                style={{ width: '100%' }}
                value={profile.empathy_level}
                onChange={(e) => handleChange('empathy_level', parseFloat(e.target.value))}
              />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px', marginBottom: '20px' }}>
              <div className="form-group" style={{ margin: 0 }}>
                <label>Response Depth</label>
                <select
                  className="form-input"
                  value={profile.response_depth}
                  onChange={(e) => handleChange('response_depth', e.target.value)}
                >
                  <option value="concise">Concise (Direct answers)</option>
                  <option value="detailed">Detailed (Thorough policy context)</option>
                </select>
              </div>

              <div className="form-group" style={{ margin: 0 }}>
                <label>Emoji Policy</label>
                <select
                  className="form-input"
                  value={profile.emoji_policy}
                  onChange={(e) => handleChange('emoji_policy', e.target.value)}
                >
                  <option value="never">Never (Strictly professional)</option>
                  <option value="occasional">Occasional (Greeting/closing only)</option>
                  <option value="frequent">Frequent (Expressive)</option>
                </select>
              </div>
            </div>

            <div className="form-group">
              <label>Custom Brand Voice Directive Prompt</label>
              <textarea
                rows={3}
                className="form-input"
                style={{ resize: 'vertical' }}
                value={profile.brand_voice_prompt || ''}
                onChange={(e) => handleChange('brand_voice_prompt', e.target.value)}
              />
            </div>

            <div className="form-group">
              <label>Widget Accent Color</label>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <input
                  type="color"
                  value={profile.widget_color_hex || '#4F46E5'}
                  onChange={(e) => handleChange('widget_color_hex', e.target.value)}
                  style={{ width: '42px', height: '42px', border: 'none', background: 'none', cursor: 'pointer' }}
                />
                <input
                  type="text"
                  className="form-input"
                  style={{ width: '140px' }}
                  value={profile.widget_color_hex || '#4F46E5'}
                  onChange={(e) => handleChange('widget_color_hex', e.target.value)}
                />
              </div>
            </div>
          </form>
        </div>

        {/* Live Preview Card */}
        <div>
          <h3 style={{ fontSize: '15px', fontWeight: 600, color: '#94a3b8', margin: '0 0 12px 0' }}>
            Live Widget Preview
          </h3>
          <div style={{
            background: '#0f172a',
            border: '1px solid #334155',
            borderRadius: '16px',
            overflow: 'hidden',
            boxShadow: '0 8px 30px rgba(0,0,0,0.5)'
          }}>
            {/* Top Brand Accent Bar */}
            <div style={{ height: '4px', background: profile.widget_color_hex || '#4F46E5' }} />

            <div style={{
              background: '#1e293b',
              padding: '16px',
              borderBottom: '1px solid #334155',
              display: 'flex',
              alignItems: 'center',
              gap: '10px'
            }}>
              <div style={{
                background: profile.widget_color_hex || '#4F46E5',
                width: '32px',
                height: '32px',
                borderRadius: '50%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                boxShadow: `0 2px 8px ${(profile.widget_color_hex || '#4F46E5')}44`
              }}>
                <Bot size={18} color={getContrastColor(profile.widget_color_hex)} />
              </div>
              <div>
                <div style={{ fontSize: '14px', fontWeight: 600 }}>{profile.name}</div>
                <div style={{ fontSize: '11px', color: '#818cf8' }}>{profile.role_title}</div>
              </div>
            </div>

            <div style={{ padding: '16px', display: 'flex', flexDirection: 'column', gap: '10px', minHeight: '180px' }}>
              <div style={{
                background: '#1e293b',
                color: '#f1f5f9',
                padding: '10px 14px',
                borderRadius: '12px',
                fontSize: '13px',
                maxWidth: '85%'
              }}>
                {profile.greeting_message}
              </div>
              <div style={{
                background: profile.widget_color_hex || '#4F46E5',
                color: getContrastColor(profile.widget_color_hex),
                padding: '10px 14px',
                borderRadius: '12px',
                fontSize: '13px',
                alignSelf: 'flex-end',
                maxWidth: '85%',
                boxShadow: `0 2px 8px ${(profile.widget_color_hex || '#4F46E5')}33`
              }}>
                Where is my order #1084?
              </div>
              <div style={{
                background: '#1e293b',
                color: '#f1f5f9',
                padding: '10px 14px',
                borderRadius: '12px',
                fontSize: '13px',
                maxWidth: '85%'
              }}>
                I verified your order in our system. It shipped via Express Logistics and is scheduled for delivery tomorrow.
              </div>
            </div>

            {/* Input Bar Preview */}
            <div style={{
              padding: '12px 16px',
              background: '#131b2e',
              borderTop: '1px solid #334155',
              display: 'flex',
              gap: '8px'
            }}>
              <input
                type="text"
                disabled
                placeholder="Type your inquiry..."
                style={{
                  flex: 1,
                  background: '#0f172a',
                  border: `1px solid ${profile.widget_color_hex || '#334155'}`,
                  color: '#94a3b8',
                  padding: '8px 12px',
                  borderRadius: '8px',
                  fontSize: '12px',
                  outline: 'none'
                }}
              />
              <button
                disabled
                style={{
                  background: profile.widget_color_hex || '#4F46E5',
                  color: getContrastColor(profile.widget_color_hex),
                  border: 'none',
                  borderRadius: '8px',
                  padding: '0 12px',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  cursor: 'default'
                }}
              >
                <Send size={14} color={getContrastColor(profile.widget_color_hex)} />
              </button>
            </div>
          </div>

          {/* Storefront Launcher Preview */}
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', marginTop: '16px', gap: '12px' }}>
            <span style={{ fontSize: '12px', color: '#64748b' }}>Storefront Launcher Preview:</span>
            <div style={{
              width: '52px',
              height: '52px',
              borderRadius: '50%',
              background: profile.widget_color_hex || '#4F46E5',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              boxShadow: `0 4px 16px ${(profile.widget_color_hex || '#4F46E5')}66`,
              cursor: 'pointer'
            }}>
              <MessageSquare size={22} color={getContrastColor(profile.widget_color_hex)} />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default AIEmployeeDesigner;
