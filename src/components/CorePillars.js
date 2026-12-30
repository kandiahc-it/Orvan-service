import React from 'react';
import { Brain, Palette, ShieldCheck, Check } from 'lucide-react';
import './CorePillars.css';

const PILLARS = [
  {
    Icon: Brain,
    title: 'Understands Your Business',
    description: 'Ingests your website URLs, PDFs, help docs, and live system databases so it operates exclusively on factual, verified company knowledge—not general internet data.',
    points: ['Website URL ingestion', 'PDF & document indexing', 'Live API integration', 'Policy knowledge base'],
    color: '#6366F1',
    glow: 'rgba(99,102,241,0.15)',
    border: 'rgba(99,102,241,0.3)',
  },
  {
    Icon: Palette,
    title: 'Sounds Like Your Brand',
    description: 'Fully customizable AI identity—set the agent name, avatar, personality, tone of voice, and language rules—so every interaction feels authentically yours.',
    points: ['Custom name & avatar', 'Tone & personality config', 'Language rules & style', 'Brand voice alignment'],
    color: '#8B5CF6',
    glow: 'rgba(139,92,246,0.15)',
    border: 'rgba(139,92,246,0.3)',
  },
  {
    Icon: ShieldCheck,
    title: 'Knows Its Limits',
    description: 'Enforces strict confidence thresholds and action permissions. When the AI is unsure, it escalates to a human with full context—never guessing, never hallucinating.',
    points: ['Confidence guardrails', 'Permissioned actions only', 'Smart human escalation', 'Zero hallucination policy'],
    color: '#10B981',
    glow: 'rgba(16,185,129,0.15)',
    border: 'rgba(16,185,129,0.3)',
  },
];

function CorePillars() {
  return (
    <section className="pillars section" id="features">
      <div className="container">
        <div className="pillars__header" style={{ textAlign: 'center', marginBottom: 60 }}>
          <div className="section-label" style={{ margin: '0 auto 20px' }}>Core Pillars</div>
          <h2 className="section-title">What Makes ORVAN <span className="gradient-text">Different</span></h2>
          <p className="section-subtitle" style={{ margin: '0 auto' }}>
            Three foundational principles that make ORVAN a true AI employee—not just another chatbot.
          </p>
        </div>

        <div className="pillars__grid">
          {PILLARS.map((pillar, i) => (
            <div key={i} className="pillar__card glass-card" style={{ '--pillar-color': pillar.color, '--pillar-glow': pillar.glow, '--pillar-border': pillar.border }}>
              <div className="pillar__icon-wrap">
                <pillar.Icon size={26} strokeWidth={1.75} color={pillar.color} />
              </div>
              <h3 className="pillar__title">{pillar.title}</h3>
              <p className="pillar__desc">{pillar.description}</p>
              <ul className="pillar__points">
                {pillar.points.map((pt, j) => (
                  <li key={j}>
                    <Check size={14} strokeWidth={2.5} color={pillar.color} />
                    {pt}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default CorePillars;
