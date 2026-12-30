import React from 'react';
import { XCircle, CheckCircle2, Wand2, Zap, Repeat2, RefreshCcw, Ban, Globe } from 'lucide-react';
import './ComparisonMatrix.css';

const OLD = [
  { icon: <XCircle size={18} strokeWidth={2} color="#FCA5A5" />, text: 'Hallucinates unapproved policies and pricing' },
  { icon: <Ban size={18} strokeWidth={2} color="#FCA5A5" />, text: 'Static document wrapper with zero live system access' },
  { icon: <RefreshCcw size={18} strokeWidth={2} color="#FCA5A5" />, text: 'Robotic tone that frustrates customers' },
  { icon: <Repeat2 size={18} strokeWidth={2} color="#FCA5A5" />, text: 'Cold handoffs forcing users to repeat themselves' },
  { icon: <Ban size={18} strokeWidth={2} color="#FCA5A5" />, text: 'No action permissions or write capabilities' },
  { icon: <XCircle size={18} strokeWidth={2} color="#FCA5A5" />, text: 'One-size-fits-all with no brand customization' },
];

const NEW = [
  { icon: <CheckCircle2 size={18} strokeWidth={2} color="#34D399" />, text: 'Strictly evidence-grounded — low-confidence guardrails enforced' },
  { icon: <Zap size={18} strokeWidth={2} color="#34D399" />, text: 'Executes real-time API actions (orders, refunds, ticket creation)' },
  { icon: <Wand2 size={18} strokeWidth={2} color="#34D399" />, text: 'Fully customizable brand persona, tone, and identity' },
  { icon: <Globe size={18} strokeWidth={2} color="#34D399" />, text: 'Context-aware human handoff with full conversation summaries' },
  { icon: <CheckCircle2 size={18} strokeWidth={2} color="#34D399" />, text: 'Permissioned read/write system actions with deterministic verification' },
  { icon: <Wand2 size={18} strokeWidth={2} color="#34D399" />, text: 'Custom name, avatar, and response style built for your brand' },
];

function ComparisonMatrix() {
  return (
    <section className="comparison section" id="how-it-works">
      <div className="container">
        <div className="comparison__header" style={{ textAlign: 'center', marginBottom: 56 }}>
          <div className="section-label" style={{ margin: '0 auto 20px' }}>The ORVAN Difference</div>
          <h2 className="section-title">Why Generic Chatbots <span className="gradient-text">Fall Short</span></h2>
          <p className="section-subtitle" style={{ margin: '0 auto' }}>
            Traditional chatbots and document wrappers leave your customers frustrated. ORVAN is a different breed.
          </p>
        </div>

        <div className="comparison__grid">
          {/* Old side */}
          <div className="comparison__card comparison__card--old">
            <div className="comparison__card-header">
              <div className="comparison__card-badge comparison__card-badge--old">
                <XCircle size={12} strokeWidth={2.5} /> Legacy Tools
              </div>
              <h3>Generic Chatbots &amp; Document Wrappers</h3>
            </div>
            <ul className="comparison__list">
              {OLD.map((item, i) => (
                <li key={i} className="comparison__item comparison__item--old">
                  <span className="comparison__item-emoji">{item.icon}</span>
                  <span>{item.text}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* VS divider */}
          <div className="comparison__vs">
            <div className="comparison__vs-circle">VS</div>
          </div>

          {/* ORVAN side */}
          <div className="comparison__card comparison__card--new glass-card">
            <div className="comparison__card-header">
              <div className="comparison__card-badge comparison__card-badge--new">
                <CheckCircle2 size={12} strokeWidth={2.5} /> ORVAN Platform
              </div>
              <h3>The AI Support Employee</h3>
            </div>
            <ul className="comparison__list">
              {NEW.map((item, i) => (
                <li key={i} className="comparison__item comparison__item--new">
                  <span className="comparison__item-emoji">{item.icon}</span>
                  <span>{item.text}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </section>
  );
}

export default ComparisonMatrix;
