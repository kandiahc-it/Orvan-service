import React, { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { Play, Volume2, Video, ArrowRight, RotateCcw } from 'lucide-react';
import DemoVideoModal from './DemoVideoModal';
import './VideoShowcase.css';

function VideoShowcase() {
  const videoRef = useRef(null);
  const [hasStarted, setHasStarted] = useState(false);
  const [hasEnded, setHasEnded] = useState(false);
  const [demoOpen, setDemoOpen] = useState(false);

  const handlePlayClick = () => {
    const el = videoRef.current;
    if (!el) return;
    if (el.ended || hasEnded) {
      el.currentTime = 0;
    }
    el.muted = false;
    setHasEnded(false);
    setHasStarted(true);
    const playPromise = el.play();
    if (playPromise && typeof playPromise.catch === 'function') {
      playPromise.catch(() => {});
    }
  };

  const showOverlay = !hasStarted || hasEnded;

  return (
    <section className="showcase section" id="spotlight">
      <div className="orb showcase__orb" aria-hidden="true"></div>

      <div className="container">
        <div className="showcase__header">
          <div className="section-label">
            <Video size={12} strokeWidth={2.5} />
            30-Second Overview
          </div>
          <h2 className="section-title">
            See <span className="gradient-text">ORVAN AI</span> in 30 Seconds
          </h2>
          <p className="section-subtitle showcase__subtitle">
            Watch how ORVAN trains exclusively on your website and policies, matches your brand colors, and escalates cleanly—without ever guessing.
          </p>
        </div>

        <div className="showcase__card">
          <div className="showcase__topbar">
            <div className="showcase__dots" aria-hidden="true">
              <span style={{ background: '#FF5F57' }}></span>
              <span style={{ background: '#FEBC2E' }}></span>
              <span style={{ background: '#28C840' }}></span>
            </div>
            <div className="showcase__topbar-title">ORVAN AI · Commercial Overview</div>
            <div className="showcase__quality-pill">
              <Volume2 size={12} strokeWidth={2.2} />
              <span>0:30 · 1080p</span>
            </div>
          </div>

          <div className="showcase__frame">
            <video
              ref={videoRef}
              className="showcase__video"
              src="/orvan-ad.mp4"
              poster="/orvan-ad-poster.jpg"
              controls={hasStarted && !hasEnded}
              playsInline
              preload="metadata"
              aria-label="ORVAN AI 30-second commercial overview video"
              onPlay={() => {
                setHasStarted(true);
                setHasEnded(false);
              }}
              onEnded={() => setHasEnded(true)}
            >
              Sorry, your browser does not support embedded MP4 videos.
            </video>

            {showOverlay && (
              <button
                type="button"
                className="showcase__overlay"
                onClick={handlePlayClick}
                aria-label={hasEnded ? 'Replay ORVAN AI 30-second commercial' : 'Play ORVAN AI 30-second commercial with sound'}
              >
                <span className="showcase__play-ring">
                  <span className="showcase__play-btn">
                    {hasEnded ? (
                      <RotateCcw size={26} strokeWidth={2.4} />
                    ) : (
                      <Play size={26} strokeWidth={2.2} fill="currentColor" style={{ marginLeft: 3 }} />
                    )}
                  </span>
                </span>
                <span className="showcase__play-label">
                  {hasEnded ? 'Replay 30s Commercial' : 'Watch 30s Commercial (With Sound)'}
                </span>
              </button>
            )}
          </div>

          <div className="showcase__footer">
            <div className="showcase__footer-note">
              <span className="showcase__live-dot" aria-hidden="true"></span>
              <span>Built-in voiceover &amp; synth overview · Zero external trackers</span>
            </div>

            <div className="showcase__footer-actions">
              <button
                type="button"
                className="btn-secondary showcase__walkthrough-btn"
                onClick={() => setDemoOpen(true)}
              >
                <Play size={13} strokeWidth={2.4} fill="currentColor" />
                Full Setup Walkthrough
              </button>
              <Link to="/register" className="btn-primary showcase__cta-btn">
                Start Free Setup
                <ArrowRight size={14} strokeWidth={2.4} />
              </Link>
            </div>
          </div>
        </div>
      </div>

      <DemoVideoModal isOpen={demoOpen} onClose={() => setDemoOpen(false)} />
    </section>
  );
}

export default VideoShowcase;
