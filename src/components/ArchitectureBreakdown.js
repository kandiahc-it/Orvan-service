import React, { useState } from 'react';
import {
  Eye, GitBranch, ShieldCheck, Zap, Compass,
  Lock, ScanSearch, Smile, CheckSquare,
  BookOpen, Database, Globe, Shuffle,
  BarChart2, AlertOctagon, FileSearch, ClipboardList,
  Package, DollarSign, Ticket, ShieldAlert,
  MessageSquare, Users, FileText, Bell
} from 'lucide-react';
import './ArchitectureBreakdown.css';

const TABS = [
  {
    key: 'observe',
    label: 'Observe',
    TabIcon: Eye,
    color: '#6366F1',
    title: 'Context Authentication & Intent Analysis',
    description: 'Before processing any request, ORVAN authenticates the user session, detects the core intent and emotional tone, and validates that the request falls within defined business scope.',
    features: [
      { FeatureIcon: Lock, title: 'User Authentication', desc: 'Validates session tokens and user context before any response' },
      { FeatureIcon: ScanSearch, title: 'Intent Detection', desc: 'NLP-powered understanding of customer goals and sub-intents' },
      { FeatureIcon: Smile, title: 'Emotional Tone Analysis', desc: 'Detects frustration, urgency, or satisfaction to modulate response style' },
      { FeatureIcon: CheckSquare, title: 'Scope Verification', desc: 'Confirms the query is within configured business boundaries' },
    ],
    badge: 'Step 1 of 5',
  },
  {
    key: 'reason',
    label: 'Reason',
    TabIcon: GitBranch,
    color: '#8B5CF6',
    title: 'Multi-Path Intelligent Query Routing',
    description: 'ORVAN\'s reasoning engine intelligently routes each query to the most appropriate data source—whether that\'s a vector knowledge base, structured SQL database, or a live REST API.',
    features: [
      { FeatureIcon: BookOpen, title: 'RAG Vector Search', desc: 'Semantic search across indexed policies, FAQs, and documentation' },
      { FeatureIcon: Database, title: 'SQL Query Engine', desc: 'Structured query against CRM, order, or product databases' },
      { FeatureIcon: Globe, title: 'REST API Calls', desc: 'Live data fetching from integrated business systems' },
      { FeatureIcon: Shuffle, title: 'Multi-Source Fusion', desc: 'Combines answers from multiple sources for comprehensive responses' },
    ],
    badge: 'Step 2 of 5',
  },
  {
    key: 'verify',
    label: 'Verify',
    TabIcon: ShieldCheck,
    color: '#10B981',
    title: 'Confidence Verification & Guardrail Enforcement',
    description: 'Every generated response is checked against its source evidence. If confidence falls below threshold, the response is blocked and escalation is triggered instead of a guess.',
    features: [
      { FeatureIcon: BarChart2, title: 'Confidence Scoring', desc: 'Each response scored against retrieved evidence sources' },
      { FeatureIcon: AlertOctagon, title: 'Hallucination Guardrail', desc: '"I don\'t know" enforced when confidence < threshold' },
      { FeatureIcon: FileSearch, title: 'Source Grounding', desc: 'Every claim traced back to a specific document or data record' },
      { FeatureIcon: ClipboardList, title: 'Audit Trail', desc: 'Full log of sources used for every response generated' },
    ],
    badge: 'Step 3 of 5',
  },
  {
    key: 'act',
    label: 'Act',
    TabIcon: Zap,
    color: '#F59E0B',
    title: 'Permissioned Read/Write System Actions',
    description: 'ORVAN can execute real actions in connected systems—checking orders, initiating approved refunds, opening tickets—all within a strictly defined permission boundary.',
    features: [
      { FeatureIcon: Package, title: 'Order Lookups', desc: 'Real-time order status from fulfillment APIs' },
      { FeatureIcon: DollarSign, title: 'Refund Processing', desc: 'Execute pre-approved refund workflows automatically' },
      { FeatureIcon: Ticket, title: 'Ticket Creation', desc: 'Opens and assigns support tickets in your helpdesk system' },
      { FeatureIcon: ShieldAlert, title: 'Permission Enforcement', desc: 'Every action verified against configured permission matrix' },
    ],
    badge: 'Step 4 of 5',
  },
  {
    key: 'navigate',
    label: 'Navigate',
    TabIcon: Compass,
    color: '#06B6D4',
    title: 'Grounded Response Delivery & Smart Escalation',
    description: 'ORVAN delivers verified, grounded responses—or escalates to a human agent with a complete conversation summary, so customers never have to repeat themselves.',
    features: [
      { FeatureIcon: MessageSquare, title: 'Grounded Responses', desc: 'Delivers answers with source citations when relevant' },
      { FeatureIcon: Users, title: 'Context-Rich Handoff', desc: 'Transfers full session context to human agents' },
      { FeatureIcon: FileText, title: 'Summary Generation', desc: 'Auto-generates conversation summary for agent review' },
      { FeatureIcon: Bell, title: 'Smart Routing', desc: 'Routes to specialized agents based on ticket category' },
    ],
    badge: 'Step 5 of 5',
  },
];

function ArchitectureBreakdown() {
  const [active, setActive] = useState(0);
  const tab = TABS[active];

  return (
    <section className="arch section" id="architecture">
      <div className="container">
        <div className="arch__header" style={{ textAlign: 'center', marginBottom: 60 }}>
          <div className="section-label" style={{ margin: '0 auto 20px' }}>ORVAN Engine</div>
          <h2 className="section-title">The <span className="gradient-text">O.R.V.A.N.</span> Framework</h2>
          <p className="section-subtitle" style={{ margin: '0 auto' }}>
            Five intelligent stages power every interaction. Explore how each layer works.
          </p>
        </div>

        {/* Tab navigation */}
        <div className="arch__tabs">
          {TABS.map((t, i) => (
            <button
              key={t.key}
              className={`arch__tab${active === i ? ' arch__tab--active' : ''}`}
              style={{ '--tab-color': t.color }}
              onClick={() => setActive(i)}
            >
              <t.TabIcon size={16} strokeWidth={2} className="arch__tab-icon" />
              <span className="arch__tab-label">{t.label}</span>
            </button>
          ))}
        </div>

        {/* Pipeline bar */}
        <div className="arch__pipeline">
          {TABS.map((t, i) => (
            <React.Fragment key={i}>
              <div className={`arch__pipeline-step${i <= active ? ' arch__pipeline-step--done' : ''}`} style={{ '--tab-color': t.color }}>
                <div className="arch__pipeline-circle">
                  {i <= active
                    ? <ShieldCheck size={14} strokeWidth={2.5} />
                    : <span>{i + 1}</span>
                  }
                </div>
                <div className="arch__pipeline-label">{t.label}</div>
              </div>
              {i < TABS.length - 1 && <div className={`arch__pipeline-line${i < active ? ' arch__pipeline-line--done' : ''}`}></div>}
            </React.Fragment>
          ))}
        </div>

        {/* Tab content */}
        <div className="arch__content glass-card" key={active} style={{ '--tab-color': tab.color }}>
          <div className="arch__content-header">
            <div className="arch__content-icon" style={{ background: `${tab.color}22`, border: `1px solid ${tab.color}44` }}>
              <tab.TabIcon size={26} strokeWidth={1.75} color={tab.color} />
            </div>
            <div>
              <div className="arch__content-badge" style={{ color: tab.color, background: `${tab.color}18`, border: `1px solid ${tab.color}33` }}>{tab.badge}</div>
              <h3 className="arch__content-title">{tab.title}</h3>
            </div>
          </div>
          <p className="arch__content-desc">{tab.description}</p>
          <div className="arch__features">
            {tab.features.map((f, i) => (
              <div className="arch__feature" key={i}>
                <div className="arch__feature-icon">
                  <f.FeatureIcon size={20} strokeWidth={1.75} color={tab.color} />
                </div>
                <div>
                  <div className="arch__feature-title">{f.title}</div>
                  <div className="arch__feature-desc">{f.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

export default ArchitectureBreakdown;
