import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Building2,
  Newspaper,
  Briefcase,
  Mail,
  Lock,
  FileText,
  ShieldCheck,
  ArrowRight,
  CheckCircle2
} from 'lucide-react';
import Navbar from '../components/Navbar';
import Footer from '../components/Footer';
import './GuidePage.css';

const INFO_PAGES = {
  about: {
    badge: 'Company · CK Tech',
    title: 'About CK Tech & ORVAN',
    subtitle: 'Building reliable, zero-hallucination AI customer support employees for modern businesses.',
    icon: Building2,
    sections: [
      {
        heading: 'Our Mission',
        body: 'CK Tech created ORVAN to bridge the gap between generic conversational chatbots and trustworthy business automation. Businesses should be able to deploy AI support that speaks in their exact brand voice and answers strictly from verified company policies.'
      },
      {
        heading: 'Built Around Verification',
        body: 'Every ORVAN interaction runs through a 5-stage Observe, Reason, Verify, Act, Navigate pipeline. Rather than guessing when source evidence is missing, ORVAN escalates cleanly to human teams with context-preserving handoff briefs.'
      },
      {
        heading: 'Continuous Knowledge Compounding',
        body: 'Unresolved questions are automatically captured in Knowledge Gap Harvest so teams can approve verified answers once and make their AI employee permanently smarter.'
      }
    ]
  },
  blog: {
    badge: 'Product Engineering',
    title: 'ORVAN Engineering & Release Notes',
    subtitle: 'How we design tenant-isolated RAG pipelines, hybrid retrieval, and safe AI workflows.',
    icon: Newspaper,
    sections: [
      {
        heading: 'Why Confidence Thresholds Beat Prompt-Only Guardrails',
        body: 'Relying solely on system prompts to prevent hallucinations still fails under ambiguous user phrasing. ORVAN pairs semantic pgvector retrieval with lexical verification and deterministic threshold gating before formatting any customer answer.'
      },
      {
        heading: 'Full-Site & Single-Page App Crawling',
        body: 'Modern storefronts and portfolios render dynamically in JavaScript. ORVAN combines HTML discovery, sitemap parsing, and headless browser rendering to index child pages cleanly without leaving behind navigation noise.'
      },
      {
        heading: 'Turning Escalations into Permanent Knowledge',
        body: 'Every fallback event logs to your tenant-scoped backlog so human support managers can turn real customer questions into indexed FAQs in a single click.'
      }
    ]
  },
  careers: {
    badge: 'Join CK Tech',
    title: 'Careers at CK Tech',
    subtitle: 'Help shape practical, trustworthy AI tooling for customer operations teams worldwide.',
    icon: Briefcase,
    sections: [
      {
        heading: 'How We Work',
        body: 'We prioritize shipping clean, dependable systems—multi-tenant data isolation, fast web interfaces, and zero-hallucination AI pipelines built on observable engineering standards.'
      },
      {
        heading: 'Areas We Hire Across',
        body: 'Applied AI & Retrieval Engineering (Python, FastAPI, pgvector), Full-Stack Product Engineering (React, TypeScript/JavaScript), and Cloud Reliability & Security.'
      },
      {
        heading: 'Interested in Collaborating?',
        body: 'Reach out via our Contact page with links to your projects, repositories, or engineering work.'
      }
    ]
  },
  contact: {
    badge: 'Get in Touch',
    title: 'Contact ORVAN & CK Tech',
    subtitle: 'Questions about enterprise onboarding, custom integrations, or platform support? Send us a note.',
    icon: Mail,
    isContact: true,
    sections: [
      {
        heading: 'Direct Support Channels',
        body: 'For immediate setup help, sign in to your workspace or review the 5-step walkthrough and FAQs in the Platform Guide.'
      }
    ]
  },
  privacy: {
    badge: 'Legal · Privacy',
    title: 'Privacy Policy',
    subtitle: 'How ORVAN AI handles organization data, uploaded documents, and customer chat transcripts.',
    icon: Lock,
    sections: [
      {
        heading: '1. Data Ownership & Tenant Partitioning',
        body: 'Organizations retain full ownership of all uploaded documents, crawled URLs, FAQs, and conversation logs. Every stored file and vector chunk is strictly keyed by tenant_id and never shared across customer workspaces or used to train external public models.'
      },
      {
        heading: '2. Data Retention & Deletion',
        body: 'Deleting a document from Knowledge Documents immediately removes its database records, cloud storage object, and pgvector embeddings.'
      },
      {
        heading: '3. Access Controls',
        body: 'Dashboard endpoints require scoped JWT bearer authentication, while customer widgets only expose public AI configuration and tenant-scoped chat responses.'
      }
    ]
  },
  terms: {
    badge: 'Legal · Terms',
    title: 'Terms of Service',
    subtitle: 'Platform usage terms for organizations deploying ORVAN AI Support Employees.',
    icon: FileText,
    sections: [
      {
        heading: '1. Authorized Use',
        body: 'Organizations are responsible for ensuring they have rights to upload documents or crawl website URLs indexed into their ORVAN workspace.'
      },
      {
        heading: '2. Subscription Tiers',
        body: 'Workspaces may operate under Starter, Growth, or Business plans and switch tiers or manage credentials anytime from Account & Workspace Settings.'
      },
      {
        heading: '3. Service Reliability',
        body: 'ORVAN enforces automated grounding guardrails and human escalation handoffs to reduce inaccurate replies, while organization administrators remain responsible for reviewing published policies and approved FAQ answers.'
      }
    ]
  },
  security: {
    badge: 'Trust & Security',
    title: 'ORVAN Security Architecture',
    subtitle: 'Multi-tenant boundaries across authentication, object storage, and vector retrieval.',
    icon: ShieldCheck,
    sections: [
      {
        heading: 'Strict Tenant Isolation',
        body: 'Every database query, storage path, and Supabase pgvector RPC call enforces mandatory tenant_id filtering, ensuring strict isolation between organizations.'
      },
      {
        heading: 'Authentication & Credential Protection',
        body: 'User passwords are salted and hashed with bcrypt, API sessions use signed JWT tokens, and private Supabase storage objects are accessed via server-side service credentials or short-lived signed URLs.'
      },
      {
        heading: 'PII & Dynamic Data Exclusions',
        body: 'ORVAN’s embedding pipeline runs exclusion rules to block indexing of raw payment card numbers, SSNs, and dynamic real-time order/inventory records into static vector storage.'
      }
    ]
  }
};

function InfoPage({ pageKey }) {
  const [scrolled, setScrolled] = useState(false);
  const [contactForm, setContactForm] = useState({ name: '', email: '', message: '' });
  const [sent, setSent] = useState(false);

  const page = INFO_PAGES[pageKey] || INFO_PAGES.about;
  const Icon = page.icon;

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'instant' });
    setSent(false);
  }, [pageKey]);

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 30);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!contactForm.email || !contactForm.message) return;
    setSent(true);
    setContactForm({ name: '', email: '', message: '' });
  };

  return (
    <div className="guide-page">
      <Navbar scrolled={scrolled} />

      <section className="guide-hero">
        <div className="container">
          <div className="section-label" style={{ margin: '0 auto 20px' }}>
            <Icon size={13} strokeWidth={2.3} />
            {page.badge}
          </div>
          <h1 className="guide-hero__title">{page.title}</h1>
          <p className="guide-hero__subtitle">{page.subtitle}</p>
        </div>
      </section>

      <section className="guide-section" style={{ borderBottom: 'none' }}>
        <div className="container">
          <div className="info-card">
            {page.sections.map((sec) => (
              <div key={sec.heading} className="info-block">
                <h3>{sec.heading}</h3>
                <p>{sec.body}</p>
              </div>
            ))}

            {page.isContact && (
              <div className="info-block">
                <h3>Send a Message</h3>
                {sent ? (
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '10px',
                    padding: '14px 18px',
                    borderRadius: '10px',
                    background: 'rgba(16, 185, 129, 0.12)',
                    border: '1px solid rgba(16, 185, 129, 0.3)',
                    color: '#34D399',
                    fontSize: '14px'
                  }}>
                    <CheckCircle2 size={18} />
                    <span>Thanks for reaching out! Our CK Tech team will review your note shortly.</span>
                  </div>
                ) : (
                  <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '12px', marginTop: '12px' }}>
                    <input
                      type="text"
                      placeholder="Your name"
                      className="info-input"
                      value={contactForm.name}
                      onChange={(e) => setContactForm((p) => ({ ...p, name: e.target.value }))}
                      required
                    />
                    <input
                      type="email"
                      placeholder="Work email"
                      className="info-input"
                      value={contactForm.email}
                      onChange={(e) => setContactForm((p) => ({ ...p, email: e.target.value }))}
                      required
                    />
                    <textarea
                      rows={4}
                      placeholder="How can we help your team?"
                      className="info-input"
                      value={contactForm.message}
                      onChange={(e) => setContactForm((p) => ({ ...p, message: e.target.value }))}
                      required
                    />
                    <button type="submit" className="btn-primary" style={{ alignSelf: 'flex-start', padding: '10px 22px', fontSize: '14px' }}>
                      Send Inquiry
                      <ArrowRight size={14} />
                    </button>
                  </form>
                )}
              </div>
            )}

            <div className="info-block" style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
              <Link to="/guide" className="btn-secondary" style={{ textDecoration: 'none', padding: '10px 18px', fontSize: '13.5px' }}>
                Read Guide & FAQs
              </Link>
              <Link to="/login" className="btn-primary" style={{ textDecoration: 'none', padding: '10px 18px', fontSize: '13.5px', display: 'inline-flex', alignItems: 'center', gap: '6px' }}>
                Sign In to Dashboard
                <ArrowRight size={14} />
              </Link>
            </div>
          </div>
        </div>
      </section>

      <Footer />
    </div>
  );
}

export default InfoPage;
