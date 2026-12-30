import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Bot, ShieldCheck, ArrowRight, UserPlus } from 'lucide-react';
import './Footer.css';

function Footer() {
  const navigate = useNavigate();
  const location = useLocation();

  const goToSection = (sectionId) => {
    if (location.pathname === '/') {
      document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth' });
    } else {
      navigate(`/#${sectionId}`);
    }
  };

  return (
    <footer className="footer" id="footer">
      {/* CTA Section */}
      <div className="footer__cta-section">
        <div className="orb" style={{ width: 400, height: 400, background: '#6366F1', top: '-100px', left: '10%', opacity: 0.12 }}></div>
        <div className="orb" style={{ width: 300, height: 300, background: '#10B981', bottom: '-50px', right: '10%', opacity: 0.08 }}></div>
        <div className="container footer__cta-inner">
          <div className="section-label" style={{ margin: '0 auto 20px' }}>Get Started</div>
          <h2 className="footer__cta-title">Deploy Your First <span className="gradient-text">AI Support Employee</span></h2>
          <p className="footer__cta-sub">
            Transform your website URL and business policies into a verified, brand-aligned AI support employee in minutes.
          </p>

          <div className="footer__cta-actions">
            <Link to="/login" className="btn-primary footer__cta-btn">
              Sign In to Dashboard
              <ArrowRight size={15} strokeWidth={2.5} />
            </Link>
            <Link to="/register" className="btn-secondary footer__cta-btn">
              <UserPlus size={15} strokeWidth={2.2} />
              Create Organization
            </Link>
          </div>
          <p className="footer__form-note" style={{ marginTop: 14 }}>
            Go live in under 15 minutes · No credit card required
          </p>
        </div>
      </div>

      {/* Bottom bar */}
      <div className="footer__bottom">
        <div className="container footer__bottom-inner">
          {/* Brand */}
          <div className="footer__brand">
            <Link to="/" className="footer__logo" style={{ textDecoration: 'none' }}>
              <div className="footer__logo-icon">
                <Bot size={18} strokeWidth={2} color="#818CF8" />
              </div>
              <span className="footer__logo-name">ORVAN</span>
            </Link>
            <p className="footer__tagline">"Your AI employee, built around your business."</p>
            <div className="footer__cktech">Powered by CK Tech</div>
          </div>

          {/* Links */}
          <div className="footer__links-group">
            <div className="footer__links-col">
              <div className="footer__links-heading">Platform</div>
              <button type="button" onClick={() => goToSection('how-it-works')}>How It Works</button>
              <button type="button" onClick={() => goToSection('features')}>Core Features</button>
              <button type="button" onClick={() => goToSection('architecture')}>Architecture</button>
              <Link to="/guide#pricing">Pricing</Link>
              <Link to="/guide">Guide &amp; FAQs</Link>
            </div>
            <div className="footer__links-col">
              <div className="footer__links-heading">Company</div>
              <Link to="/about">About CK Tech</Link>
              <Link to="/blog">Blog</Link>
              <Link to="/careers">Careers</Link>
              <Link to="/contact">Contact</Link>
            </div>
            <div className="footer__links-col">
              <div className="footer__links-heading">Legal</div>
              <Link to="/privacy">Privacy Policy</Link>
              <Link to="/terms">Terms of Service</Link>
              <Link to="/security">Security</Link>
            </div>
          </div>
        </div>

        <div className="footer__divider"></div>
        <div className="container footer__legal">
          <span>© 2027 ORVAN Platform. Powered by CK Tech. All rights reserved.</span>
          <span className="footer__trust">
            <ShieldCheck size={13} strokeWidth={2} style={{ display: 'inline', verticalAlign: 'middle', marginRight: 4 }} />
            SOC 2 Ready &nbsp;·&nbsp; GDPR Compliant &nbsp;·&nbsp; Zero Hallucination Guarantee
          </span>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
