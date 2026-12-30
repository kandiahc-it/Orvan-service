import React, { useState, useEffect, useCallback } from 'react';
import { NavLink, Outlet, useNavigate, Link } from 'react-router-dom';
import { 
  Bot, 
  LayoutDashboard, 
  Sparkles, 
  Inbox, 
  HelpCircle, 
  LogOut, 
  ShieldCheck, 
  Globe,
  Settings as SettingsIcon
} from 'lucide-react';
import api from '../services/api';
import './Dashboard.css';

function DashboardLayout() {
  const navigate = useNavigate();
  const [tenant, setTenant] = useState(null);
  const [user, setUser] = useState(() => JSON.parse(localStorage.getItem('orvan_user') || '{}'));
  const tenantId = localStorage.getItem('orvan_tenant_id');

  const fetchLayoutData = useCallback(async () => {
    try {
      const [tenantResp, meResp] = await Promise.all([
        api.get('/tenants/current'),
        api.get('/auth/me')
      ]);
      setTenant(tenantResp.data);
      const updatedUser = meResp.data;
      setUser(updatedUser);
      localStorage.setItem('orvan_user', JSON.stringify({
        id: updatedUser.id,
        email: updatedUser.email,
        full_name: updatedUser.full_name || '',
        role: updatedUser.role
      }));
    } catch (err) {
      console.error('Failed to load tenant/user info', err);
    }
  }, []);

  useEffect(() => {
    if (tenantId) fetchLayoutData();

    const handleProfileUpdate = () => {
      setUser(JSON.parse(localStorage.getItem('orvan_user') || '{}'));
      if (tenantId) fetchLayoutData();
    };
    window.addEventListener('orvan-profile-updated', handleProfileUpdate);
    return () => window.removeEventListener('orvan-profile-updated', handleProfileUpdate);
  }, [tenantId, fetchLayoutData]);

  const handleLogout = () => {
    localStorage.removeItem('orvan_token');
    localStorage.removeItem('orvan_tenant_id');
    localStorage.removeItem('orvan_user');
    navigate('/login');
  };

  return (
    <div className="dashboard-app">
      {/* Sidebar */}
      <aside className="dashboard-sidebar">
        <div className="sidebar-brand">
          <div style={{ background: '#4F46E5', padding: '6px', borderRadius: '8px', display: 'flex' }}>
            <Bot size={20} color="#ffffff" />
          </div>
          <div>
            <div style={{ fontWeight: 700, fontSize: '16px', letterSpacing: '-0.3px' }}>ORVAN AI</div>
            <div style={{ fontSize: '11px', color: '#818CF8' }}>Control Plane</div>
          </div>
        </div>

        <nav className="sidebar-nav">
          <NavLink 
            to="/dashboard" 
            end
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <LayoutDashboard size={18} />
            <span>Overview</span>
          </NavLink>

          <NavLink 
            to="/dashboard/simulator" 
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Bot size={18} />
            <span>Live Chat Simulator</span>
          </NavLink>

          <NavLink 
            to="/dashboard/ai-employee" 
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Sparkles size={18} />
            <span>AI Employee Profile</span>
          </NavLink>

          <NavLink 
            to="/dashboard/documents" 
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <ShieldCheck size={18} />
            <span>Knowledge Documents</span>
          </NavLink>

          <NavLink 
            to="/dashboard/inbox" 
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <Inbox size={18} />
            <span>Support Inbox</span>
          </NavLink>

          <NavLink 
            to="/dashboard/knowledge-gaps" 
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <HelpCircle size={18} />
            <span>Knowledge Gaps</span>
          </NavLink>

          <NavLink 
            to="/dashboard/settings" 
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <SettingsIcon size={18} />
            <span>Settings</span>
          </NavLink>

          <div style={{ height: '1px', background: 'rgba(255,255,255,0.06)', margin: '12px 0' }} />

          <a href="/" className="nav-item">
            <Globe size={18} />
            <span>Public Welcome Page</span>
          </a>
        </nav>

        <div className="sidebar-footer">
          <div className="tenant-badge">
            <div className="tenant-badge-name">{tenant?.business_name || 'My Organization'}</div>
            <div className="tenant-badge-tier">Plan: {tenant?.plan_tier || 'Starter'}</div>
          </div>
          <button 
            onClick={handleLogout}
            style={{
              width: '100%',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '8px 12px',
              background: 'transparent',
              border: '1px solid rgba(255,255,255,0.08)',
              borderRadius: '6px',
              color: '#94a3b8',
              cursor: 'pointer',
              fontSize: '13px'
            }}
          >
            <LogOut size={16} />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main App Area */}
      <div className="dashboard-main">
        <header className="dashboard-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            <span style={{ fontSize: '13px', color: '#64748b' }}>Active Tenant ID:</span>
            <code style={{ background: '#1e293b', padding: '3px 8px', borderRadius: '4px', fontSize: '12px', color: '#818cf8' }}>
              {tenantId || 'unscoped'}
            </code>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '12px', color: '#10b981' }}>
              <ShieldCheck size={16} />
              <span>Zero-Hallucination Guardrails Active</span>
            </div>
            <Link
              to="/dashboard/settings"
              style={{
                fontSize: '13px',
                color: '#cbd5e1',
                textDecoration: 'none',
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '4px 10px',
                borderRadius: '6px',
                background: 'rgba(255,255,255,0.04)',
                border: '1px solid rgba(255,255,255,0.07)'
              }}
              title="Open Account & Billing Settings"
            >
              <span>{user.full_name || user.email || 'Admin'}</span>
              <SettingsIcon size={13} color="#818cf8" />
            </Link>
          </div>
        </header>

        <main className="dashboard-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export default DashboardLayout;
