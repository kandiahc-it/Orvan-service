import React from 'react';
import { TrendingUp, BarChart2, FileText, Bell, Zap, Layers } from 'lucide-react';
import './KnowledgeGap.css';

const GAP_ITEMS = [
  { GapIcon: BarChart2, title: 'Escalation Tracking', desc: 'Every unresolved query is logged with context and frequency data' },
  { GapIcon: FileText, title: 'Gap Report Generation', desc: 'Automated weekly reports listing the most common knowledge gaps' },
  { GapIcon: Bell, title: 'Team Notifications', desc: 'Support managers receive instant alerts for critical missing policies' },
  { GapIcon: Zap, title: 'One-Click Update', desc: 'Add missing knowledge directly from the report dashboard' },
];

function KnowledgeGap() {
  return (
    <section className="gap section" id="intelligence">
      <div className="container">
        <div className="gap__inner">
          {/* Left text */}
          <div className="gap__text">
            <div className="section-label">Continuous Intelligence</div>
            <h2 className="section-title">Every Escalation Makes Your System <span className="gradient-text">Smarter</span></h2>
            <p className="section-subtitle">
              ORVAN doesn't just handle today's questions—it learns from every gap. When the AI escalates because it lacks knowledge, that interaction automatically generates a prioritized <strong style={{ color: '#F1F5F9' }}>Knowledge Gap Report</strong>.
            </p>
            <p style={{ marginTop: 20, color: 'var(--text-secondary)', lineHeight: 1.7 }}>
              Support teams see exactly what's missing, what's asked most, and can update the knowledge base with a single click—making the AI employee smarter with every interaction.
            </p>
            <div className="gap__highlight">
              <div className="gap__highlight-icon">
                <TrendingUp size={22} strokeWidth={2} color="#818CF8" />
              </div>
              <div>
                <div className="gap__highlight-title">Compounding Intelligence</div>
                <div className="gap__highlight-desc">Performance improves autonomously every week without manual retraining</div>
              </div>
            </div>
          </div>

          {/* Right: Gap Report card */}
          <div className="gap__card glass-card">
            <div className="gap__card-header">
              <div className="gap__card-title">
                <span className="gap__card-dot"></span>
                Knowledge Gap Report
              </div>
              <div className="gap__card-meta">Week of Oct 13–19 · Auto-generated</div>
            </div>

            <div className="gap__report-items">
              {[
                { topic: 'International shipping timelines', count: 47, priority: 'HIGH' },
                { topic: 'Bulk order discount thresholds', count: 34, priority: 'HIGH' },
                { topic: 'Express return eligibility rules', count: 28, priority: 'MED' },
                { topic: 'Gift wrapping options & pricing', count: 15, priority: 'LOW' },
              ].map((item, i) => (
                <div key={i} className="gap__report-item">
                  <div className="gap__report-left">
                    <div className="gap__report-topic">{item.topic}</div>
                    <div className="gap__report-count">{item.count} escalations this week</div>
                  </div>
                  <div className={`gap__report-priority gap__report-priority--${item.priority.toLowerCase()}`}>{item.priority}</div>
                </div>
              ))}
            </div>

            <button className="gap__update-btn btn-primary" style={{ width: '100%', justifyContent: 'center', marginTop: 8 }}>
              <Layers size={15} strokeWidth={2} />
              Update Knowledge Base
            </button>

            <div className="gap__features">
              {GAP_ITEMS.map((item, i) => (
                <div key={i} className="gap__feature">
                  <div className="gap__feature-icon">
                    <item.GapIcon size={16} strokeWidth={2} color="#818CF8" />
                  </div>
                  <div>
                    <div className="gap__feature-title">{item.title}</div>
                    <div className="gap__feature-desc">{item.desc}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

export default KnowledgeGap;
