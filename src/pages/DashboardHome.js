import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { 
  FileText, 
  Layers, 
  MessageSquare, 
  AlertCircle, 
  HelpCircle, 
  Code, 
  Sparkles, 
  ArrowUpRight 
} from 'lucide-react';
import api, { buildWidgetEmbedSnippet } from '../services/api';
import './Dashboard.css';

function DashboardHome() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const tenantId = localStorage.getItem('orvan_tenant_id');

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const resp = await api.get('/tenants/stats');
        setStats(resp.data);
      } catch (err) {
        console.error('Failed to load stats', err);
      } finally {
        setLoading(false);
      }
    };
    fetchStats();
  }, []);

  const metrics = stats?.metrics || {
    documents_indexed: 0,
    vector_chunks: 0,
    total_conversations: 0,
    pending_human_escalations: 0,
    unresolved_knowledge_gaps: 0
  };

  return (
    <div>
      <div style={{ marginBottom: '28px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 6px 0' }}>
          Autonomous Digital Worker Overview
        </h1>
        <p style={{ color: '#94a3b8', fontSize: '14px', margin: 0 }}>
          Real-time metrics, multi-tenant isolation status, and active operational telemetry.
        </p>
      </div>

      {/* Metrics Row */}
      <div className="metrics-grid">
        <div className="metric-card">
          <div className="metric-header">
            <span className="metric-title">Documents Ingested</span>
            <FileText size={18} color="#818CF8" />
          </div>
          <div className="metric-value">{loading ? '...' : metrics.documents_indexed}</div>
          <div className="metric-trend">R2 Object Storage ($0 Egress)</div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span className="metric-title">Vector Chunks Indexed</span>
            <Layers size={18} color="#38BDF8" />
          </div>
          <div className="metric-value">{loading ? '...' : metrics.vector_chunks}</div>
          <div className="metric-trend">Strict tenant_id payload tags</div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span className="metric-title">Customer Sessions</span>
            <MessageSquare size={18} color="#10B981" />
          </div>
          <div className="metric-value">{loading ? '...' : metrics.total_conversations}</div>
          <div className="metric-trend">5-stage ORVAN pipeline</div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span className="metric-title">Pending Human Escalations</span>
            <AlertCircle size={18} color="#F59E0B" />
          </div>
          <div className="metric-value">{loading ? '...' : metrics.pending_human_escalations}</div>
          <div className="metric-trend" style={{ color: '#F59E0B' }}>
            Requires agent review
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-header">
            <span className="metric-title">Knowledge Gaps Harvest</span>
            <HelpCircle size={18} color="#EC4899" />
          </div>
          <div className="metric-value">{loading ? '...' : metrics.unresolved_knowledge_gaps}</div>
          <div className="metric-trend" style={{ color: '#EC4899' }}>
            Unanswered queries logged
          </div>
        </div>
      </div>

      {/* Action Modules */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '24px' }}>
        {/* Quick Config Card */}
        <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
            <Sparkles size={20} color="#818CF8" />
            <h3 style={{ margin: 0, fontSize: '17px', fontWeight: 600 }}>Digital Worker Persona</h3>
          </div>
          <p style={{ color: '#94a3b8', fontSize: '13.5px', lineHeight: 1.5, marginBottom: '20px' }}>
            Configure your AI employee's name, role title, greeting, tone balance (casual to formal), and empathy policy.
          </p>
          <Link 
            to="/dashboard/ai-employee"
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              background: '#4F46E5',
              color: '#ffffff',
              padding: '8px 16px',
              borderRadius: '8px',
              fontSize: '13px',
              fontWeight: 500,
              textDecoration: 'none'
            }}
          >
            <span>Open AI Identity Designer</span>
            <ArrowUpRight size={15} />
          </Link>
        </div>

        {/* Embed Widget Snippet */}
        <div style={{ background: '#0f1626', border: '1px solid rgba(255,255,255,0.07)', borderRadius: '14px', padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '14px' }}>
            <Code size={20} color="#38BDF8" />
            <h3 style={{ margin: 0, fontSize: '17px', fontWeight: 600 }}>Embed Chat Widget</h3>
          </div>
          <p style={{ color: '#94a3b8', fontSize: '13.5px', lineHeight: 1.5, marginBottom: '16px' }}>
            Copy and paste this script tag into any storefront or web application:
          </p>
          <pre style={{
            background: '#090d16',
            border: '1px solid #1e293b',
            borderRadius: '8px',
            padding: '12px',
            fontSize: '12px',
            color: '#38bdf8',
            overflowX: 'auto',
            margin: 0
          }}>
            {buildWidgetEmbedSnippet(tenantId)}
          </pre>
        </div>
      </div>
    </div>
  );
}

export default DashboardHome;
