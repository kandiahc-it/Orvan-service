import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  User,
  Building2,
  CreditCard,
  Lock,
  LogOut,
  CheckCircle,
  Copy,
  Check,
  Shield,
  Sparkles
} from 'lucide-react';
import api from '../services/api';
import './Dashboard.css';

const PLAN_OPTIONS = [
  {
    id: 'starter',
    name: 'Starter',
    price: '$0',
    period: '/month',
    tagline: 'Free-tier Turso + R2',
    features: [
      '1 Autonomous AI Employee',
      'Standard Knowledge Base & PDF RAG',
      'Zero-hallucination guardrail verifier',
      'Embeddable web chat widget'
    ]
  },
  {
    id: 'growth',
    name: 'Growth',
    price: '$49',
    period: '/month',
    tagline: 'Scale RAG + Live APIs',
    features: [
      'Expanded vector document ingestion',
      'Live order & inventory tool execution',
      'Human escalation inbox & handoff briefs',
      'Knowledge gap auto-harvesting loop'
    ]
  },
  {
    id: 'business',
    name: 'Business',
    price: '$199',
    period: '/month',
    tagline: 'Dedicated Isolated Cluster',
    features: [
      'Dedicated tenant isolation capacity',
      'Custom RBAC & compliance audit trails',
      'Priority inference & SLA guarantees',
      'Multi-integration webhook orchestration'
    ]
  }
];

function Settings() {
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [userProfile, setUserProfile] = useState({
    id: '',
    email: '',
    full_name: '',
    role: 'owner',
    tenant_id: ''
  });
  const [tenantInfo, setTenantInfo] = useState({
    id: '',
    business_name: '',
    plan_tier: 'starter',
    status: 'active'
  });

  // Editable form states
  const [fullName, setFullName] = useState('');
  const [businessName, setBusinessName] = useState('');
  const [selectedPlan, setSelectedPlan] = useState('starter');

  // Password form state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  // Status feedback
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingOrg, setSavingOrg] = useState(false);
  const [savingPlan, setSavingPlan] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);
  const [copiedTenant, setCopiedTenant] = useState(false);

  const [notice, setNotice] = useState({ type: '', text: '' });

  const showNotice = (type, text) => {
    setNotice({ type, text });
    setTimeout(() => setNotice({ type: '', text: '' }), 4000);
  };

  useEffect(() => {
    const loadSettings = async () => {
      try {
        const [meResp, tenantResp] = await Promise.all([
          api.get('/auth/me'),
          api.get('/tenants/current')
        ]);
        const me = meResp.data;
        const ten = tenantResp.data;

        setUserProfile(me);
        setFullName(me.full_name || '');

        setTenantInfo(ten);
        setBusinessName(ten.business_name || '');
        setSelectedPlan(ten.plan_tier || 'starter');
      } catch (err) {
        console.error('Failed to load settings', err);
        showNotice('error', 'Failed to load account settings from server.');
      } finally {
        setLoading(false);
      }
    };
    loadSettings();
  }, []);

  const syncLocalStorageAndLayout = (updatedUser, updatedTenant) => {
    const existing = JSON.parse(localStorage.getItem('orvan_user') || '{}');
    const mergedUser = {
      ...existing,
      id: updatedUser?.id || existing.id,
      email: updatedUser?.email || existing.email,
      full_name: updatedUser?.full_name !== undefined ? updatedUser.full_name : existing.full_name,
      role: updatedUser?.role || existing.role
    };
    localStorage.setItem('orvan_user', JSON.stringify(mergedUser));
    if (updatedTenant?.plan_tier) {
      localStorage.setItem('orvan_plan_tier', updatedTenant.plan_tier);
    }
    window.dispatchEvent(new Event('orvan-profile-updated'));
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    if (!fullName.trim()) {
      showNotice('error', 'Please enter your name before saving.');
      return;
    }
    setSavingProfile(true);
    try {
      const resp = await api.put('/auth/me', { full_name: fullName.trim() });
      setUserProfile(resp.data);
      setFullName(resp.data.full_name || '');
      syncLocalStorageAndLayout(resp.data, null);
      showNotice('success', 'Your profile name has been updated.');
    } catch (err) {
      showNotice('error', err.response?.data?.detail || 'Could not update profile.');
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSaveOrganization = async (e) => {
    e.preventDefault();
    if (businessName.trim().length < 2) {
      showNotice('error', 'Organization name must be at least 2 characters.');
      return;
    }
    setSavingOrg(true);
    try {
      const resp = await api.put('/tenants/current', { business_name: businessName.trim() });
      setTenantInfo(resp.data);
      setBusinessName(resp.data.business_name);
      syncLocalStorageAndLayout(null, resp.data);
      showNotice('success', 'Organization details saved.');
    } catch (err) {
      showNotice('error', err.response?.data?.detail || 'Could not update organization name.');
    } finally {
      setSavingOrg(false);
    }
  };

  const handleSavePlan = async (planId) => {
    setSelectedPlan(planId);
    setSavingPlan(true);
    try {
      const resp = await api.put('/tenants/current', { plan_tier: planId });
      setTenantInfo(resp.data);
      setSelectedPlan(resp.data.plan_tier);
      syncLocalStorageAndLayout(null, resp.data);
      showNotice('success', `Workspace plan updated to ${resp.data.plan_tier.toUpperCase()}.`);
    } catch (err) {
      setSelectedPlan(tenantInfo.plan_tier);
      showNotice('error', err.response?.data?.detail || 'Failed to change plan tier.');
    } finally {
      setSavingPlan(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    if (newPassword !== confirmPassword) {
      showNotice('error', 'New password and confirmation do not match.');
      return;
    }
    setSavingPassword(true);
    try {
      await api.put('/auth/password', {
        current_password: currentPassword,
        new_password: newPassword
      });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
      showNotice('success', 'Password changed successfully.');
    } catch (err) {
      showNotice('error', err.response?.data?.detail || 'Could not update password.');
    } finally {
      setSavingPassword(false);
    }
  };

  const handleCopyTenantId = () => {
    if (!tenantInfo.id) return;
    navigator.clipboard.writeText(tenantInfo.id);
    setCopiedTenant(true);
    setTimeout(() => setCopiedTenant(false), 2000);
  };

  const handleSignOut = () => {
    localStorage.removeItem('orvan_token');
    localStorage.removeItem('orvan_tenant_id');
    localStorage.removeItem('orvan_user');
    localStorage.removeItem('orvan_plan_tier');
    navigate('/login');
  };

  if (loading) {
    return <div style={{ color: '#94a3b8' }}>Loading Account & Workspace Settings...</div>;
  }

  return (
    <div style={{ maxWidth: '1040px' }}>
      {/* Page Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '28px', flexWrap: 'wrap', gap: '16px' }}>
        <div>
          <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 6px 0' }}>
            Account & Workspace Settings
          </h1>
          <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
            Manage your personal profile, organization details, plan & billing tier, password, and session.
          </p>
        </div>

        <button
          onClick={handleSignOut}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            background: 'rgba(239, 68, 68, 0.12)',
            border: '1px solid rgba(239, 68, 68, 0.3)',
            color: '#fca5a5',
            padding: '9px 16px',
            borderRadius: '8px',
            fontSize: '13.5px',
            fontWeight: 600,
            cursor: 'pointer'
          }}
        >
          <LogOut size={16} />
          <span>Sign Out</span>
        </button>
      </div>

      {/* Feedback Banner */}
      {notice.text && (
        <div
          style={{
            background: notice.type === 'success' ? 'rgba(16, 185, 129, 0.15)' : 'rgba(239, 68, 68, 0.15)',
            border: `1px solid ${notice.type === 'success' ? 'rgba(16, 185, 129, 0.35)' : 'rgba(239, 68, 68, 0.35)'}`,
            color: notice.type === 'success' ? '#34d399' : '#fca5a5',
            padding: '12px 16px',
            borderRadius: '10px',
            marginBottom: '22px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
            fontSize: '13.5px'
          }}
        >
          <CheckCircle size={18} />
          <span>{notice.text}</span>
        </div>
      )}

      {/* Top Row: User Profile & Organization */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '24px', marginBottom: '24px' }}>
        {/* User Profile Card */}
        <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '18px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <User size={20} color="#818CF8" />
              <h2 style={{ margin: 0, fontSize: '17px', fontWeight: 600 }}>User Profile</h2>
            </div>
            <span style={{
              fontSize: '11px',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
              background: 'rgba(99, 102, 241, 0.15)',
              color: '#818cf8',
              border: '1px solid rgba(99, 102, 241, 0.3)',
              padding: '3px 10px',
              borderRadius: '12px',
              fontWeight: 600
            }}>
              {userProfile.role}
            </span>
          </div>

          <form onSubmit={handleSaveProfile}>
            <div className="form-group">
              <label htmlFor="settingsFullName">Your Full Name</label>
              <input
                id="settingsFullName"
                type="text"
                className="form-input"
                placeholder="Enter your name"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label htmlFor="settingsEmail">Work Email (Account Login)</label>
              <input
                id="settingsEmail"
                type="email"
                className="form-input"
                value={userProfile.email}
                disabled
                style={{ opacity: 0.65, cursor: 'not-allowed' }}
              />
            </div>

            <button
              type="submit"
              disabled={savingProfile}
              style={{
                background: '#4F46E5',
                color: '#ffffff',
                border: 'none',
                borderRadius: '8px',
                padding: '9px 18px',
                fontSize: '13.5px',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              {savingProfile ? 'Saving...' : 'Save Name'}
            </button>
          </form>
        </div>

        {/* Organization Settings Card */}
        <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '18px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <Building2 size={20} color="#38BDF8" />
              <h2 style={{ margin: 0, fontSize: '17px', fontWeight: 600 }}>Organization Workspace</h2>
            </div>
            <span style={{
              fontSize: '11px',
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
              background: 'rgba(16, 185, 129, 0.15)',
              color: '#34d399',
              border: '1px solid rgba(16, 185, 129, 0.3)',
              padding: '3px 10px',
              borderRadius: '12px',
              fontWeight: 600
            }}>
              {tenantInfo.status}
            </span>
          </div>

          <form onSubmit={handleSaveOrganization}>
            <div className="form-group">
              <label htmlFor="settingsBusinessName">Business / Organization Name</label>
              <input
                id="settingsBusinessName"
                type="text"
                className="form-input"
                value={businessName}
                onChange={(e) => setBusinessName(e.target.value)}
                required
                minLength={2}
              />
            </div>

            <div className="form-group">
              <label>Isolated Tenant ID</label>
              <div style={{ display: 'flex', gap: '8px' }}>
                <input
                  type="text"
                  className="form-input"
                  value={tenantInfo.id}
                  disabled
                  style={{ opacity: 0.75, fontFamily: 'monospace', fontSize: '13px' }}
                />
                <button
                  type="button"
                  onClick={handleCopyTenantId}
                  style={{
                    background: '#1e293b',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: '8px',
                    color: '#cbd5e1',
                    padding: '0 14px',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontSize: '12.5px'
                  }}
                >
                  {copiedTenant ? <Check size={14} color="#34d399" /> : <Copy size={14} />}
                  <span>{copiedTenant ? 'Copied' : 'Copy'}</span>
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={savingOrg}
              style={{
                background: '#0ea5e9',
                color: '#0f172a',
                border: 'none',
                borderRadius: '8px',
                padding: '9px 18px',
                fontSize: '13.5px',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              {savingOrg ? 'Saving...' : 'Save Organization'}
            </button>
          </form>
        </div>
      </div>

      {/* Middle Row: Plan & Payment Tier Selection */}
      <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '24px', marginBottom: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '8px', flexWrap: 'wrap', gap: '10px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <CreditCard size={20} color="#10B981" />
            <h2 style={{ margin: 0, fontSize: '17px', fontWeight: 600 }}>Subscription Plan & Payment Options</h2>
          </div>
          <span style={{ fontSize: '12.5px', color: '#94a3b8' }}>
            Active tier: <strong style={{ color: '#818cf8', textTransform: 'uppercase' }}>{tenantInfo.plan_tier}</strong>
          </span>
        </div>
        <p style={{ color: '#94a3b8', fontSize: '13px', margin: '0 0 20px 0' }}>
          Switch between the three serverless workspace tiers configured at onboarding. Changes save immediately to your tenant record.
        </p>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '16px' }}>
          {PLAN_OPTIONS.map((plan) => {
            const isCurrent = tenantInfo.plan_tier === plan.id;
            const isUpdatingThis = savingPlan && selectedPlan === plan.id;

            return (
              <div
                key={plan.id}
                style={{
                  background: isCurrent ? 'rgba(79, 70, 229, 0.12)' : '#090d16',
                  border: isCurrent ? '1.5px solid #6366f1' : '1px solid rgba(255,255,255,0.08)',
                  borderRadius: '12px',
                  padding: '20px',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'space-between',
                  transition: 'border-color 0.2s'
                }}
              >
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
                    <span style={{ fontSize: '16px', fontWeight: 700, color: '#f8fafc' }}>{plan.name}</span>
                    {isCurrent && (
                      <span style={{
                        fontSize: '11px',
                        background: '#4F46E5',
                        color: '#ffffff',
                        padding: '2px 8px',
                        borderRadius: '10px',
                        fontWeight: 600
                      }}>
                        Current Plan
                      </span>
                    )}
                  </div>

                  <div style={{ display: 'flex', alignItems: 'baseline', gap: '4px', marginBottom: '4px' }}>
                    <span style={{ fontSize: '26px', fontWeight: 700, color: '#f8fafc' }}>{plan.price}</span>
                    <span style={{ fontSize: '12.5px', color: '#94a3b8' }}>{plan.period}</span>
                  </div>
                  <div style={{ fontSize: '12px', color: '#818cf8', marginBottom: '14px' }}>{plan.tagline}</div>

                  <ul style={{ listStyle: 'none', padding: 0, margin: '0 0 18px 0', display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {plan.features.map((feat, idx) => (
                      <li key={idx} style={{ fontSize: '12.5px', color: '#cbd5e1', display: 'flex', alignItems: 'flex-start', gap: '8px' }}>
                        <Sparkles size={13} color="#34d399" style={{ marginTop: '3px', flexShrink: 0 }} />
                        <span>{feat}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <button
                  type="button"
                  disabled={isCurrent || savingPlan}
                  onClick={() => handleSavePlan(plan.id)}
                  style={{
                    width: '100%',
                    padding: '9px 14px',
                    borderRadius: '8px',
                    border: isCurrent ? '1px solid rgba(99, 102, 241, 0.4)' : 'none',
                    background: isCurrent ? 'transparent' : '#4F46E5',
                    color: isCurrent ? '#818cf8' : '#ffffff',
                    fontSize: '13px',
                    fontWeight: 600,
                    cursor: isCurrent ? 'default' : 'pointer',
                    opacity: savingPlan && !isUpdatingThis ? 0.6 : 1
                  }}
                >
                  {isCurrent ? 'Active Plan' : isUpdatingThis ? 'Updating Plan...' : `Switch to ${plan.name}`}
                </button>
              </div>
            );
          })}
        </div>
      </div>

      {/* Bottom Row: Security & Session Management */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '24px' }}>
        {/* Password Change */}
        <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '18px' }}>
            <Lock size={20} color="#F59E0B" />
            <h2 style={{ margin: 0, fontSize: '17px', fontWeight: 600 }}>Security & Password</h2>
          </div>

          <form onSubmit={handleChangePassword}>
            <div className="form-group">
              <label htmlFor="currentPassword">Current Password</label>
              <input
                id="currentPassword"
                type="password"
                className="form-input"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="newPassword">New Password (min. 8 characters)</label>
              <input
                id="newPassword"
                type="password"
                className="form-input"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                minLength={8}
                required
              />
            </div>

            <div className="form-group">
              <label htmlFor="confirmPassword">Confirm New Password</label>
              <input
                id="confirmPassword"
                type="password"
                className="form-input"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                minLength={8}
                required
              />
            </div>

            <button
              type="submit"
              disabled={savingPassword}
              style={{
                background: '#1e293b',
                color: '#f8fafc',
                border: '1px solid rgba(255,255,255,0.12)',
                borderRadius: '8px',
                padding: '9px 18px',
                fontSize: '13.5px',
                fontWeight: 600,
                cursor: 'pointer'
              }}
            >
              {savingPassword ? 'Updating...' : 'Update Password'}
            </button>
          </form>
        </div>

        {/* Account Session & Sign Out */}
        <div style={{
          background: '#0f1626',
          border: '1px solid rgba(255,255,255,0.07)',
          borderRadius: '14px',
          padding: '24px',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between'
        }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
              <Shield size={20} color="#34d399" />
              <h2 style={{ margin: 0, fontSize: '17px', fontWeight: 600 }}>Active Session</h2>
            </div>
            <p style={{ color: '#94a3b8', fontSize: '13.5px', lineHeight: 1.55, margin: '0 0 18px 0' }}>
              You are currently signed in to <strong style={{ color: '#f8fafc' }}>{tenantInfo.business_name}</strong> as{' '}
              <strong style={{ color: '#f8fafc' }}>{userProfile.full_name || userProfile.email}</strong>.
              Signing out clears your JWT session token from this browser.
            </p>
            <div style={{
              background: '#090d16',
              border: '1px solid #1e293b',
              borderRadius: '8px',
              padding: '12px 14px',
              fontSize: '12.5px',
              color: '#94a3b8',
              marginBottom: '20px'
            }}>
              <div>Account Email: <span style={{ color: '#e2e8f0' }}>{userProfile.email}</span></div>
              <div style={{ marginTop: '4px' }}>Workspace Plan: <span style={{ color: '#818cf8', textTransform: 'uppercase' }}>{tenantInfo.plan_tier}</span></div>
            </div>
          </div>

          <button
            type="button"
            onClick={handleSignOut}
            style={{
              width: '100%',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              gap: '8px',
              background: 'rgba(239, 68, 68, 0.14)',
              border: '1px solid rgba(239, 68, 68, 0.35)',
              color: '#fca5a5',
              padding: '11px 18px',
              borderRadius: '8px',
              fontSize: '14px',
              fontWeight: 600,
              cursor: 'pointer'
            }}
          >
            <LogOut size={16} />
            <span>Sign Out of ORVAN AI</span>
          </button>
        </div>
      </div>
    </div>
  );
}

export default Settings;
