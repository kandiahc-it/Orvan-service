import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ShieldCheck, Play, CheckCircle2, UserCheck, Lock,
  Cpu, BookOpen, Globe, Zap, User, ArrowRight,
  AlertCircle
} from 'lucide-react';
import './Hero.css';
import DemoVideoModal from './DemoVideoModal';

const CHAT_MESSAGES = [
  { role: 'user', text: 'What\'s the status of order #ORV-9284?', delay: 0 },
  { role: 'system', text: 'Authenticating user context...', delay: 900, isSystem: true, icon: 'lock' },
  { role: 'system', text: 'Querying order management API...', delay: 1800, isSystem: true, icon: 'zap' },
  { role: 'agent', text: 'Hi Sarah! Your order #ORV-9284 is out for delivery and estimated to arrive today by 4 PM. Would you like to track it live?', delay: 2800 },
  { role: 'user', text: 'Can I get a refund if it\'s damaged?', delay: 3600 },
  { role: 'system', text: 'Checking refund policy — confidence: 97%...', delay: 4400, isSystem: true, icon: 'check' },
  { role: 'agent', text: 'Yes! Our policy covers damage claims within 48 hours of delivery. I\'ve opened a pre-emptive ticket #TK-5512 for you just in case.', delay: 5200 },
  { role: 'user', text: 'Can you waive the restocking fee?', delay: 6100 },
  { role: 'system', text: 'Low confidence — escalating to human agent...', delay: 6900, isSystem: true, icon: 'alert', isEscalate: true },
  { role: 'escalate', text: 'Transferring to Lisa (Senior Support) with full context. No need to repeat yourself!', delay: 7700 },
];

const SystemIcon = ({ icon }) => {
  const props = { size: 12, strokeWidth: 2.5 };
  if (icon === 'lock') return <Lock {...props} />;
  if (icon === 'zap') return <Zap {...props} />;
  if (icon === 'check') return <CheckCircle2 {...props} />;
  if (icon === 'alert') return <AlertCircle {...props} />;
  return null;
};

function Hero() {
  const navigate = useNavigate();
  const [visibleMessages, setVisibleMessages] = useState([]);
  const chatRef = useRef(null);
  const [started, setStarted] = useState(false);
  const [demoOpen, setDemoOpen] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setStarted(true), 800);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!started) return;
    CHAT_MESSAGES.forEach((msg, i) => {
      setTimeout(() => {
        setVisibleMessages(prev => [...prev, i]);
        if (chatRef.current) chatRef.current.scrollTop = chatRef.current.scrollHeight;
      }, msg.delay);
    });
  }, [started]);

  const goToSignIn = () => {
    navigate('/login');
  };

  return (
    <section className="hero section" id="hero">
      <div className="orb hero__orb1" style={{ width: 500, height: 500, background: '#6366F1', top: '-100px', left: '-150px' }}></div>
      <div className="orb hero__orb2" style={{ width: 400, height: 400, background: '#06B6D4', bottom: '-50px', right: '-100px' }}></div>

      <div className="container">
        <div className="hero__grid">
          {/* Left: copy */}
          <div className="hero__copy">
            <div className="section-label">
              <Cpu size={12} strokeWidth={2.5} />
              AI-Powered Customer Support
            </div>

            <h1 className="hero__headline">
              Meet Your <span className="gradient-text">AI Employee</span>—Built Around Your Business
            </h1>

            <p className="hero__subheadline">
              Transform your website URL and core systems into an active, brand-aligned AI support employee in minutes. Not a generic chatbot—a secure, action-capable digital teammate.
            </p>

            <div className="hero__ctas">
              <button
                type="button"
                className="btn-primary hero__btn-primary"
                onClick={goToSignIn}
              >
                Get Started
                <ArrowRight size={15} strokeWidth={2.5} />
              </button>
              <button
                type="button"
                className="btn-secondary hero__btn-secondary"
                onClick={() => setDemoOpen(true)}
              >
                <Play size={14} strokeWidth={2.5} fill="currentColor" />
                Watch Product Demo
              </button>
            </div>

            {/* Trust banner */}
            <div className="hero__trust">
              <div className="hero__trust-icon">
                <ShieldCheck size={18} strokeWidth={2} color="#10B981" />
              </div>
              <div>
                <span className="hero__trust-label">Guaranteed Zero Hallucinations</span>
                <span className="hero__trust-text"> — If it doesn't know, it doesn't guess.</span>
              </div>
            </div>

            {/* Stats */}
            <div className="hero__stats">
              {[
                { value: '97%', label: 'Resolution Rate' },
                { value: '<2s', label: 'Avg Response' },
                { value: '0%', label: 'Hallucination Rate' },
              ].map(stat => (
                <div key={stat.label} className="hero__stat">
                  <span className="hero__stat-value">{stat.value}</span>
                  <span className="hero__stat-label">{stat.label}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Right: mockup */}
          <div className="hero__mockup animate-float">
            <div className="mockup__window">
              <div className="mockup__titlebar">
                <div className="mockup__dots">
                  <span style={{ background: '#FF5F57' }}></span>
                  <span style={{ background: '#FEBC2E' }}></span>
                  <span style={{ background: '#28C840' }}></span>
                </div>
                <div className="mockup__title">ORVAN Support Agent · Live</div>
                <div className="mockup__status-badge">
                  <span className="mockup__live-dot"></span> Active
                </div>
              </div>

              <div className="mockup__chat" ref={chatRef}>
                {CHAT_MESSAGES.map((msg, i) => (
                  visibleMessages.includes(i) && (
                    <div key={i} className={`mockup__msg mockup__msg--${msg.isEscalate ? 'escalate' : msg.role}`}>
                      {msg.isSystem && (
                        <span className="mockup__system-line">
                          <SystemIcon icon={msg.icon} />
                          {msg.text}
                        </span>
                      )}
                      {!msg.isSystem && (
                        <>
                          {msg.role === 'agent' && (
                            <div className="mockup__avatar mockup__avatar--agent">
                              <Cpu size={13} strokeWidth={2} />
                            </div>
                          )}
                          {msg.role === 'escalate' && (
                            <div className="mockup__avatar mockup__avatar--escalate">
                              <UserCheck size={13} strokeWidth={2} />
                            </div>
                          )}
                          <div className="mockup__bubble">{msg.text}</div>
                          {msg.role === 'user' && (
                            <div className="mockup__avatar mockup__avatar--user">
                              <User size={13} strokeWidth={2} />
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  )
                ))}
                {visibleMessages.length < CHAT_MESSAGES.length && (
                  <div className="mockup__typing">
                    <span></span><span></span><span></span>
                  </div>
                )}
              </div>

              {/* Input bar */}
              <div className="mockup__input">
                <div className="mockup__input-field">Type a message...</div>
                <button className="mockup__send">
                  <ArrowRight size={15} strokeWidth={2.5} color="#818CF8" />
                </button>
              </div>
            </div>

            {/* Floating cards */}
            <div className="mockup__floating mockup__floating--rag">
              <div className="mockup__floating-icon"><BookOpen size={18} strokeWidth={2} color="#818CF8" /></div>
              <div>
                <div className="mockup__floating-title">RAG Search</div>
                <div className="mockup__floating-sub">Policy verified</div>
              </div>
            </div>
            <div className="mockup__floating mockup__floating--api">
              <div className="mockup__floating-icon"><Globe size={18} strokeWidth={2} color="#34D399" /></div>
              <div>
                <div className="mockup__floating-title">API Connected</div>
                <div className="mockup__floating-sub">Order data live</div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <DemoVideoModal isOpen={demoOpen} onClose={() => setDemoOpen(false)} />
    </section>
  );
}

export default Hero;
