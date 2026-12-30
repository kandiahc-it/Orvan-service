import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Bot, Menu, X } from 'lucide-react';
import './Navbar.css';

function Navbar({ scrolled }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  const scrollTo = (id) => {
    if (location.pathname === '/') {
      const el = document.getElementById(id);
      if (el) el.scrollIntoView({ behavior: 'smooth' });
    } else {
      navigate(`/#${id}`);
    }
    setMenuOpen(false);
  };

  return (
    <nav className={`navbar${scrolled ? ' navbar--scrolled' : ''}`}>
      <div className="navbar__inner container">
        {/* Logo */}
        <Link to="/" className="navbar__logo" style={{ textDecoration: 'none' }}>
          <div className="navbar__logo-icon">
            <Bot size={18} strokeWidth={2} color="#818CF8" />
          </div>
          <span className="navbar__logo-text">ORVAN</span>
          <div className="navbar__cktech">Powered by CK Tech</div>
        </Link>

        {/* Nav links */}
        <div className={`navbar__links${menuOpen ? ' navbar__links--open' : ''}`}>
          <button type="button" onClick={() => scrollTo('how-it-works')}>How It Works</button>
          <button type="button" onClick={() => scrollTo('features')}>Features</button>
          <button type="button" onClick={() => scrollTo('architecture')}>Architecture</button>
          <button type="button" onClick={() => scrollTo('onboarding')}>Get Started</button>
          <button type="button" onClick={() => { navigate('/guide'); setMenuOpen(false); }}>Guide &amp; FAQs</button>
        </div>

        {/* Right items */}
        <div className="navbar__right">
          <Link
            to="/login"
            style={{
              color: '#cbd5e1',
              fontSize: '13.5px',
              fontWeight: 500,
              textDecoration: 'none',
              padding: '8px 12px',
              borderRadius: '6px',
              transition: 'color 0.2s'
            }}
          >
            Sign In
          </Link>
          <Link
            to="/dashboard"
            className="btn-primary navbar__cta"
            style={{ textDecoration: 'none', display: 'inline-flex', alignItems: 'center', justifyContent: 'center' }}
          >
            Dashboard
          </Link>
          <button className="navbar__hamburger" onClick={() => setMenuOpen(!menuOpen)} aria-label="menu">
            {menuOpen ? <X size={22} color="var(--text-secondary)" /> : <Menu size={22} color="var(--text-secondary)" />}
          </button>
        </div>
      </div>
    </nav>
  );
}

export default Navbar;
