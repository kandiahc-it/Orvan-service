import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import api from '../services/api';
import OrvanLogo from '../components/OrvanLogo';
import './Dashboard.css';

function Register() {
  const navigate = useNavigate();
  const [fullName, setFullName] = useState('');
  const [businessName, setBusinessName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [planTier, setPlanTier] = useState('starter');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const response = await api.post('/auth/register', {
        business_name: businessName,
        email,
        full_name: fullName,
        password,
        plan_tier: planTier
      });
      const data = response.data;

      // Save tenant context
      localStorage.setItem('orvan_token', data.access_token);
      localStorage.setItem('orvan_tenant_id', data.tenant_id);
      localStorage.setItem('orvan_user', JSON.stringify({
        id: data.user_id,
        email: data.email,
        full_name: data.full_name || fullName || '',
        role: data.role
      }));

      navigate('/dashboard');
    } catch (err) {
      const msg = err.response?.data?.detail || 'Onboarding failed. Please review details.';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="auth-card">
        <div className="auth-header">
          <div className="auth-logo">
            <OrvanLogo size={32} />
            <span>ORVAN AI</span>
          </div>
          <h1 className="auth-title">Onboard Organization</h1>
          <p className="auth-subtitle">Initialize your multi-tenant digital worker account</p>
        </div>

        {error && <div className="auth-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="fullName">Your Name</label>
            <input
              id="fullName"
              type="text"
              className="form-input"
              placeholder="e.g. Alex Morgan"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label htmlFor="businessName">Business / Organization Name</label>
            <input
              id="businessName"
              type="text"
              required
              className="form-input"
              placeholder="e.g. Acme Commerce"
              value={businessName}
              onChange={(e) => setBusinessName(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label htmlFor="email">Admin Work Email</label>
            <input
              id="email"
              type="email"
              required
              className="form-input"
              placeholder="owner@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Admin Password (min. 8 characters)</label>
            <input
              id="password"
              type="password"
              required
              minLength={8}
              className="form-input"
              placeholder="••••••••"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label htmlFor="planTier">Serverless Plan Tier</label>
            <select
              id="planTier"
              className="form-input"
              value={planTier}
              onChange={(e) => setPlanTier(e.target.value)}
            >
              <option value="starter">Starter (Free-tier Turso + R2)</option>
              <option value="growth">Growth (Scale RAG + Live APIs)</option>
              <option value="business">Business (Dedicated Isolated Cluster)</option>
            </select>
          </div>

          <button type="submit" className="auth-btn-primary" disabled={loading}>
            {loading ? 'Provisioning Digital Worker...' : 'Create Account & Launch'}
          </button>
        </form>

        <div className="auth-footer">
          Already registered? <Link to="/login">Sign In</Link>
        </div>
        <div style={{ marginTop: '16px', textAlign: 'center' }}>
          <Link to="/" style={{ color: '#64748b', fontSize: '12px', textDecoration: 'none' }}>
            ← Back to Welcome Page
          </Link>
        </div>
      </div>
    </div>
  );
}

export default Register;
