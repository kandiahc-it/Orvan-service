import React, { useEffect, useState } from 'react';
import {
  X, Play, Globe, Sparkles, ShieldCheck, HelpCircle, ArrowRight, Video
} from 'lucide-react';
import { DEMO_VIDEO_URL, getYouTubeEmbedUrl } from '../config/demoVideo';
import './DemoVideoModal.css';

const WALKTHROUGH_CHAPTERS = [
  {
    step: '01',
    title: 'Connect Website & Policies',
    summary: 'Paste your website URL or upload PDFs, DOCX, and FAQs. ORVAN crawls child pages, chunks knowledge, and stores tenant-isolated vectors in Supabase.',
    icon: Globe,
    color: '#6366F1'
  },
  {
    step: '02',
    title: 'Customize AI Employee Identity',
    summary: 'Configure your digital worker name, greeting, empathy balance, response depth, and brand widget colors with a live widget preview.',
    icon: Sparkles,
    color: '#8B5CF6'
  },
  {
    step: '03',
    title: 'Zero-Hallucination Chat & Escalation',
    summary: 'Customers get concise, policy-grounded answers with citations—or seamless human handoff briefs in the Support Inbox when human judgment is needed.',
    icon: ShieldCheck,
    color: '#10B981'
  },
  {
    step: '04',
    title: 'Close Knowledge Gaps in One Click',
    summary: 'Unanswered inquiries automatically appear in Knowledge Gaps. Approve an answer once to embed it instantly into vector memory.',
    icon: HelpCircle,
    color: '#06B6D4'
  }
];

function DemoVideoModal({ isOpen, onClose, videoUrl = DEMO_VIDEO_URL }) {
  const [activeChapter, setActiveChapter] = useState(0);
  const embedUrl = getYouTubeEmbedUrl(videoUrl);

  useEffect(() => {
    if (!isOpen) return undefined;
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const CurrentIcon = WALKTHROUGH_CHAPTERS[activeChapter].icon;

  return (
    <div
      className="demo-modal__backdrop"
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="ORVAN AI Platform Demo Video"
    >
      <div className="demo-modal__container" onClick={(e) => e.stopPropagation()}>
        <div className="demo-modal__header">
          <div className="demo-modal__badge">
            <Video size={14} strokeWidth={2.2} />
            <span>ORVAN Product Walkthrough</span>
          </div>
          <button
            type="button"
            className="demo-modal__close"
            onClick={onClose}
            aria-label="Close demo modal"
          >
            <X size={18} />
          </button>
        </div>

        {embedUrl ? (
          <div className="demo-modal__video-frame">
            <iframe
              src={embedUrl}
              title="ORVAN AI Customer Support Employee Demo"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
              allowFullScreen
            />
          </div>
        ) : (
          <div className="demo-modal__preview">
            <div className="demo-modal__stage">
              <div
                className="demo-modal__stage-icon"
                style={{ background: `${WALKTHROUGH_CHAPTERS[activeChapter].color}22`, borderColor: `${WALKTHROUGH_CHAPTERS[activeChapter].color}55` }}
              >
                <CurrentIcon size={28} color={WALKTHROUGH_CHAPTERS[activeChapter].color} />
              </div>
              <div className="demo-modal__stage-step">
                STEP {WALKTHROUGH_CHAPTERS[activeChapter].step} OF 04
              </div>
              <h3 className="demo-modal__stage-title">
                {WALKTHROUGH_CHAPTERS[activeChapter].title}
              </h3>
              <p className="demo-modal__stage-desc">
                {WALKTHROUGH_CHAPTERS[activeChapter].summary}
              </p>
            </div>

            <div className="demo-modal__chapters">
              {WALKTHROUGH_CHAPTERS.map((ch, idx) => {
                const Icon = ch.icon;
                const active = idx === activeChapter;
                return (
                  <button
                    key={ch.step}
                    type="button"
                    className={`demo-modal__chapter${active ? ' demo-modal__chapter--active' : ''}`}
                    onClick={() => setActiveChapter(idx)}
                  >
                    <Icon size={15} color={active ? ch.color : '#94A3B8'} />
                    <span>{ch.step}. {ch.title}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <div className="demo-modal__footer">
          <div className="demo-modal__footer-note">
            <Play size={13} color="#34D399" fill="#34D399" />
            <span>Deploy your AI support employee in under 15 minutes</span>
          </div>
          <a href="/register" className="btn-primary demo-modal__cta">
            Start Free Setup
            <ArrowRight size={14} />
          </a>
        </div>
      </div>
    </div>
  );
}

export default DemoVideoModal;
