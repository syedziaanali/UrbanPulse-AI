import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import Navbar from '../components/Navbar';
import HeroSection from '../components/HeroSection';
import FeaturesSection from '../components/FeaturesSection';
import AboutSection from '../components/AboutSection';
import Footer from '../components/Footer';
import DemoModal from '../components/DemoModal';

const OBSERVED_SECTIONS = ['home', 'features', 'about', 'contact'];

/**
 * Primary UrbanPulse AI landing page composing the sticky navbar, hero, 6-card row, about, and footer.
 */
export default function LandingPage() {
  const [activeSection, setActiveSection] = useState('home');
  const [isDemoOpen, setIsDemoOpen] = useState(false);
  const { hash, state } = useLocation();

  useEffect(() => {
    if (state?.openDemo) {
      setIsDemoOpen(true);
    }
  }, [state]);

  useEffect(() => {
    if (!hash) return;
    const targetId = hash.slice(1);
    const el = document.getElementById(targetId);
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, [hash]);

  useEffect(() => {
    const handleScroll = () => {
      const scrollPos = window.scrollY + 140;
      let current = 'home';

      for (const sectionId of OBSERVED_SECTIONS) {
        const el = document.getElementById(sectionId);
        if (el && el.offsetTop <= scrollPos) {
          current = sectionId;
        }
      }

      if (
        window.innerHeight + window.scrollY >=
        document.documentElement.scrollHeight - 40
      ) {
        current = 'contact';
      }

      setActiveSection(current);
    };

    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll();
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar
        activeSection={activeSection}
        onWatchDemo={() => setIsDemoOpen(true)}
      />

      <main className="flex-1">
        <HeroSection onWatchDemo={() => setIsDemoOpen(true)} />
        <FeaturesSection />
        <AboutSection onWatchDemo={() => setIsDemoOpen(true)} />
      </main>

      <Footer />

      <DemoModal isOpen={isDemoOpen} onClose={() => setIsDemoOpen(false)} />
    </div>
  );
}
