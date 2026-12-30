import React from 'react';
import { Link2, Search, Paintbrush, Rocket, ArrowRight, Clock } from 'lucide-react';
import './OnboardingWorkflow.css';

const STEPS = [
  {
    num: 1,
    StepIcon: Link2,
    title: 'Input Website URL & Documents',
    desc: 'Enter your website link or upload PDF files, help articles, and policy documents. ORVAN begins ingesting your business knowledge immediately.',
    detail: 'Enter link or upload files',
    color: '#6366F1',
  },
  {
    num: 2,
    StepIcon: Search,
    title: 'Instant Business Discovery',
    desc: 'AI automatically classifies your products, FAQs, pricing, return policies, and support workflows into a structured knowledge system.',
    detail: 'Auto-classifies products, FAQs & policies',
    color: '#8B5CF6',
  },
  {
    num: 3,
    StepIcon: Paintbrush,
    title: 'Design Identity & Authority',
    desc: 'Set your AI employee\'s name, tone, avatar, and personality. Configure which API permissions it has to read and write in your systems.',
    detail: 'Configure name, tone, avatar & API access',
    color: '#10B981',
  },
  {
    num: 4,
    StepIcon: Rocket,
    title: 'Integrate & Launch',
    desc: 'Test your AI employee in the playground environment, then deploy the widget to your website with a single click. Go live in minutes.',
    detail: 'Test in playground → deploy with 1 click',
    color: '#06B6D4',
  },
];

function OnboardingWorkflow() {
  return (
    <section className="onboard section" id="onboarding">
      <div className="container">
        <div className="onboard__header" style={{ textAlign: 'center', marginBottom: 64 }}>
          <div className="section-label" style={{ margin: '0 auto 20px' }}>Quick Setup</div>
          <h2 className="section-title">From URL to <span className="gradient-text">Active AI Employee</span></h2>
          <p className="section-subtitle" style={{ margin: '0 auto' }}>
            Deploy your fully operational AI support employee in four simple steps—no engineers required.
          </p>
        </div>

        <div className="onboard__timeline">
          {STEPS.map((step, i) => (
            <React.Fragment key={step.num}>
              <div className="onboard__step">
                <div className="onboard__step-icon-wrap" style={{ '--step-color': step.color }}>
                  <step.StepIcon size={24} strokeWidth={2} color="#fff" />
                  <div className="onboard__step-num">{step.num}</div>
                </div>
                <div className="onboard__step-card glass-card">
                  <div className="onboard__step-tag" style={{ color: step.color, background: `${step.color}15`, border: `1px solid ${step.color}30` }}>Step {step.num}</div>
                  <h3 className="onboard__step-title">{step.title}</h3>
                  <p className="onboard__step-desc">{step.desc}</p>
                  <div className="onboard__step-detail" style={{ borderColor: `${step.color}30`, color: step.color }}>
                    <ArrowRight size={12} strokeWidth={2.5} />
                    {step.detail}
                  </div>
                </div>
              </div>
              {i < STEPS.length - 1 && (
                <div className="onboard__connector">
                  <div className="onboard__connector-line"></div>
                  <ArrowRight size={18} strokeWidth={2} color="var(--text-muted)" />
                </div>
              )}
            </React.Fragment>
          ))}
        </div>

        {/* Time badge */}
        <div className="onboard__time-badge">
          <Clock size={18} strokeWidth={2} color="var(--text-muted)" />
          Average setup time: <strong style={{ color: '#10B981', marginLeft: 4 }}>Under 15 minutes</strong>
        </div>
      </div>
    </section>
  );
}

export default OnboardingWorkflow;
