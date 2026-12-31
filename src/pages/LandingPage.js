import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import '../App.css';
import Navbar from '../components/Navbar';
import Hero from '../components/Hero';
import VideoShowcase from '../components/VideoShowcase';
import ComparisonMatrix from '../components/ComparisonMatrix';
import CorePillars from '../components/CorePillars';
import ArchitectureBreakdown from '../components/ArchitectureBreakdown';
import OnboardingWorkflow from '../components/OnboardingWorkflow';
import KnowledgeGap from '../components/KnowledgeGap';
import Footer from '../components/Footer';

function LandingPage() {
  const [scrolled, setScrolled] = useState(false);
  const location = useLocation();

  useEffect(() => {
    const handleScroll = () => setScrolled(window.scrollY > 30);
    window.addEventListener('scroll', handleScroll);
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  useEffect(() => {
    if (location.hash) {
      const targetId = location.hash.replace('#', '');
      setTimeout(() => {
        document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth' });
      }, 60);
    } else {
      window.scrollTo({ top: 0, behavior: 'instant' });
    }
  }, [location]);

  return (
    <div className="App">
      <Navbar scrolled={scrolled} />
      <Hero />
      <VideoShowcase />
      <ComparisonMatrix />
      <CorePillars />
      <ArchitectureBreakdown />
      <OnboardingWorkflow />
      <KnowledgeGap />
      <Footer />
    </div>
  );
}

export default LandingPage;
