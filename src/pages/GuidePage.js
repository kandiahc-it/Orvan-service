import React, { useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  BookOpen,
  UserPlus,
  Sparkles,
  Upload,
  MessageSquare,
  Inbox,
  HelpCircle,
  ChevronDown,
  Check,
  ArrowRight,
  Code,
  Video
} from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import { DEMO_VIDEO_URL, getYouTubeEmbedUrl } from '../config/demoVideo';
import { buildWidgetEmbedSnippet } from '../services/api';
import './GuidePage.css';

const GUIDE_STEPS = [
  {
    step: 'Step 01',
    title: 'Create Your Organization',
    desc: 'Register your organization account with your business name, work email, password, and plan tier.',
    points: [
      'Instant tenant-isolated workspace created',
      'Default AI Employee provisioned automatically',
      'Role-based owner authentication via JWT'
    ],
    icon: UserPlus,
    color: '#6366F1'
  },
  {
    step: 'Step 02',
    title: 'Design AI Employee Identity',
    desc: 'Open AI Employee Profile to tailor how your support assistant looks and speaks to customers.',
    points: [
      'Set name, role title, greeting, and brand color',
      'Tune tone balance, empathy, and concise/detailed mode',
      'Preview live chat bubble & launcher in real time'
    ],
    icon: Sparkles,
    color: '#8B5CF6'
  },
  {
    step: 'Step 03',
    title: 'Ingest Website & Policies',
    desc: 'Open Knowledge Documents to feed verified business knowledge—never public internet guesses.',
    points: [
      'Upload PDF, DOCX, CSV, or TXT policy files',
      'Crawl your website URL (root + child SPA pages)',
      'Verify grounding confidence before going live'
    ],
    icon: Upload,
    color: '#06B6D4'
  },
  {
    step: 'Step 04',
    title: 'Test & Embed Chat Widget',
    desc: 'Test queries in Live Chat Simulator, then paste the single script snippet from Overview onto your site.',
    points: [
      'Inspect confidence score & verified chunk citations',
      'Monitor per-stage latency across the 5-stage pipeline',
      'Drop one <script> tag into any storefront or app'
    ],
    icon: MessageSquare,
    color: '#10B981'
  },
  {
    step: 'Step 05',
    title: 'Handle Escalations & Gaps',
    desc: 'Review escalated sessions in Support Inbox and turn unanswered queries into instant FAQs.',
    points: [
      'Auto-generated 3-sentence human handoff briefs',
      'Reply directly from the shared Support Inbox',
      'Approve Knowledge Gaps to index new answers in 1 click'
    ],
    icon: Inbox,
    color: '#F59E0B'
  }
];

const PLANS = [
  {
    id: 'starter',
    name: 'Starter',
    price: '$0',
    tagline: 'Launch quickly on serverless cloud storage & pgvector search.',
    features: [
      '1 Autonomous AI Employee',
      'Document uploads, URL crawling & FAQs',
      'Zero-hallucination guardrail verifier',
      'Embeddable web chat widget'
    ]
  },
  {
    id: 'growth',
    name: 'Growth',
    price: '$49',
    featured: true,
    tagline: 'Full operational workflows for growing customer support teams.',
    features: [
      'Expanded vector document ingestion',
      'Live order & inventory tool execution',
      'Support Inbox & automated handoff briefs',
      'Knowledge Gap Harvest auto-learning loop'
    ]
  },
  {
    id: 'business',
    name: 'Business',
    price: '$199',
    tagline: 'Dedicated tenant capacity, governance & custom integrations.',
    features: [
      'Dedicated tenant isolation capacity',
      'Custom RBAC & compliance audit trails',
      'Priority inference & SLA guarantees',
      'Multi-integration webhook orchestration'
    ]
  }
];

const FAQS = [
  {
    q: 'How does ORVAN guarantee zero hallucinations?',
    a: 'Every policy or product question passes through Stage 3 Grounding Verification. ORVAN retrieves tenant-scoped vector chunks and requires confidence above threshold before generating a concise reply. If verified evidence is missing, it never guesses—it responds with a safe fallback and logs the question to Knowledge Gaps.'
  },
  {
    q: 'What documents and websites can I train ORVAN on?',
    a: 'You can upload .pdf, .docx, .csv, and .txt files, paste manual policy FAQs, or enter a website URL. The multi-page crawler supports both standard HTML sites and JavaScript-rendered single-page apps, automatically discovering and indexing internal child pages.'
  },
  {
    q: 'How do I add the ORVAN AI chat widget to my own website?',
    a: 'Sign in to your dashboard, open Overview, and copy the Embed Chat Widget <script> snippet containing your unique data-tenant-id. Paste that tag before the closing </body> tag of your storefront, landing page, or web application.'
  },
  {
    q: 'How is my business data isolated from other customers?',
    a: 'Every organization gets a unique tenant_id enforced across authentication tokens, relational database rows, private cloud file keys, and Supabase pgvector similarity queries. One tenant can never retrieve another tenant’s documents or conversations.'
  },
  {
    q: 'What happens when a customer asks for a human agent?',
    a: 'When a customer explicitly asks for a human or triggers frustration thresholds, ORVAN immediately escalates the thread to pending_human, creates a structured 3-sentence handoff brief, and surfaces the full transcript in Support Inbox so your team can take over without asking the customer to repeat themselves.'
  },
  {
    q: 'Can I change my AI employee’s branding or subscription plan later?',
    a: 'Yes. You can update your AI employee’s name, greeting, tone, response depth, and widget color anytime in AI Employee Profile, and switch between Starter, Growth, and Business plans anytime in Settings.'
  }
];

function GuidePage() {
  const [scrolled, setScrolled] = useState(false);
  const [openFaq, setOpenFaq] = useState(0);
  const location = useLocation();
  const embedUrl = getYouTubeEmbedUrl(DEMO_VIDEO_URL, { autoplay: false });

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 30);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    if (location.hash) {
      const id = location.hash.replace('#', '');
      setTimeout(() => {
        document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });
      }, 60);
    } else {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
  }, [location]);

  return (
    <div className="guide-page">
      <Navbar scrolled={scrolled} />

      {/* Header */}
      <section className="guide-hero">
        <div className="container">
          <div className="section-label" style={{ margin: '0 auto 20px' }}>
            <BookOpen size={13} strokeWidth={2.3} />
            Platform Guide & FAQs
          </div>
          <h1 className="guide-hero__title">
            How to Use <span className="gradient-text">ORVAN AI</span>
          </h1>
          <p className="guide-hero__subtitle">
            Go from website URL or PDF policies to a live, brand-aligned AI Customer Support Employee in under 15 minutes.
          </p>
          <div className="guide-hero__pills">
            {embedUrl && <a href="#demo-video" className="guide-pill-link">Demo Video</a>}
            <a href="#how-to-use" className="guide-pill-link">5-Step Guide</a>
            <a href="#widget-embed" className="guide-pill-link">Embed Widget</a>
            <a href="#pricing" className="guide-pill-link">Plans & Pricing</a>
            <a href="#faqs" className="guide-pill-link">FAQs</a>
          </div>
        </div>
      </section>

      {embedUrl && (
        <section className="guide-section" id="demo-video">
          <div className="container">
            <div className="guide-section__head" style={{ textAlign: 'center' }}>
              <div className="section-label" style={{ margin: '0 auto 16px' }}>
                <Video size={13} strokeWidth={2.3} />
                Video Walkthrough
              </div>
              <h2 className="section-title">Watch <span className="gradient-text">ORVAN AI in Action</span></h2>
              <p className="section-subtitle" style={{ margin: '0 auto' }}>
                See how to create an organization account, train your AI employee, and go live on your site.
              </p>
            </div>
            <div className="guide-video-card">
              <div className="guide-video-frame">
                <iframe
                  src={embedUrl}
                  title="ORVAN AI Product Demo Walkthrough"
                  allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
                  allowFullScreen
                />
              </div>
            </div>
          </div>
        </section>
      )}

      {/* How to Use Steps */}
      <section className="guide-section" id="how-to-use">
        <div className="container">
          <div className="guide-section__head">
            <div className="section-label">Step-by-Step Walkthrough</div>
            <h2 className="section-title">Launch & Operate in <span className="gradient-text">Five Clear Steps</span></h2>
          </div>

          <div className="guide-steps">
            {GUIDE_STEPS.map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.step} className="guide-step-card">
                  <div className="guide-step-card__top">
                    <div
                      className="guide-step-card__icon"
                      style={{ background: `${item.color}1e`, border: `1px solid ${item.color}44` }}
                    >
                      <Icon size={20} color={item.color} />
                    </div>
                    <span className="guide-step-card__num">{item.step}</span>
                  </div>
                  <h3>{item.title}</h3>
                  <p>{item.desc}</p>
                  <ul>
                    {item.points.map((pt) => (
                      <li key={pt}>
                        <Check size={14} color={item.color} strokeWidth={2.5} />
                        <span>{pt}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>

          {/* Embed Widget Quick Reference */}
          <div className="guide-snippet" id="widget-embed">
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '6px' }}>
              <Code size={18} color="#38BDF8" />
              <h3 style={{ margin: 0, fontSize: '17px' }}>Website Integration Snippet</h3>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: '14px', margin: 0 }}>
              Copy your organization’s tenant-scoped snippet from Dashboard Overview and paste it into any storefront or web app:
            </p>
            <pre>
              {buildWidgetEmbedSnippet('ten_your_org_id')}
            </pre>
            <div style={{ marginTop: '16px', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
              <Link to="/register" className="btn-primary" style={{ textDecoration: 'none', padding: '10px 20px', fontSize: '13.5px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                Create Organization Account
                <ArrowRight size={14} />
              </Link>
              <Link to="/login" className="btn-secondary" style={{ textDecoration: 'none', padding: '10px 20px', fontSize: '13.5px' }}>
                Sign In to Dashboard
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Plans & Pricing */}
      <section className="guide-section" id="pricing">
        <div className="container">
          <div className="guide-section__head">
            <div className="section-label">Plans & Pricing</div>
            <h2 className="section-title">Simple Multi-Tenant <span className="gradient-text">Plans</span></h2>
          </div>

          <div className="guide-plans">
            {PLANS.map((plan) => (
              <div
                key={plan.id}
                className={`guide-plan-card${plan.featured ? ' guide-plan-card--featured' : ''}`}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h3 style={{ margin: 0, fontSize: '20px' }}>{plan.name}</h3>
                  {plan.featured && (
                    <span style={{ fontSize: '11px', fontWeight: 700, padding: '3px 9px', borderRadius: '999px', background: 'rgba(99,102,241,0.2)', color: '#818CF8' }}>
                      Popular
                    </span>
                  )}
                </div>
                <div className="guide-plan-price">
                  {plan.price} <span>/month</span>
                </div>
                <p style={{ margin: 0, fontSize: '13.5px', color: 'var(--text-secondary)', lineHeight: 1.55 }}>
                  {plan.tagline}
                </p>
                <ul style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: '8px', marginTop: '6px' }}>
                  {plan.features.map((feat) => (
                    <li key={feat} style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '13.5px', color: '#cbd5e1' }}>
                      <Check size={14} color="#34D399" strokeWidth={2.5} />
                      <span>{feat}</span>
                    </li>
                  ))}
                </ul>
                <Link
                  to="/register"
                  className={plan.featured ? 'btn-primary' : 'btn-secondary'}
                  style={{ marginTop: 'auto', textDecoration: 'none', justifyContent: 'center', display: 'inline-flex', padding: '11px 16px', fontSize: '13.5px' }}
                >
                  Start with {plan.name}
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FAQs */}
      <section className="guide-section" id="faqs" style={{ borderBottom: 'none' }}>
        <div className="container" style={{ maxWidth: '880px' }}>
          <div className="guide-section__head" style={{ textAlign: 'center' }}>
            <div className="section-label" style={{ margin: '0 auto 16px' }}>
              <HelpCircle size={13} strokeWidth={2.3} />
              Frequently Asked Questions
            </div>
            <h2 className="section-title">Everything You Need to <span className="gradient-text">Know</span></h2>
          </div>

          <div className="guide-faq-list">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <div key={item.q} className="guide-faq-item">
                  <button
                    type="button"
                    className="guide-faq-btn"
                    aria-expanded={isOpen}
                    onClick={() => setOpenFaq(isOpen ? -1 : idx)}
                  >
                    <span>{item.q}</span>
                    <ChevronDown
                      size={18}
                      color="#94A3B8"
                      style={{
                        flexShrink: 0,
                        transform: isOpen ? 'rotate(180deg)' : 'rotate(0deg)',
                        transition: 'transform 0.2s ease'
                      }}
                    />
                  </button>
                  {isOpen && <div className="guide-faq-answer">{item.a}</div>}
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}

export default GuidePage;
