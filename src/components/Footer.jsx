import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Mail, MapPin } from 'lucide-react';
import BrandLogo from './BrandLogo';

const FOOTER_LINKS = [
  { label: 'Home', id: 'home' },
  { label: 'Features', id: 'features' },
  { label: 'About', id: 'about' },
  { label: 'Contact', id: 'contact' },
];

/**
 * Compact, minimal footer with UrbanPulse AI brand, description, section links, and copyright.
 */
export default function Footer() {
  const location = useLocation();
  const navigate = useNavigate();

  const handleLinkClick = (sectionId) => {
    if (location.pathname !== '/') {
      navigate(`/#${sectionId}`);
      return;
    }
    document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  return (
    <footer
      id="contact"
      className="scroll-mt-24 border-t border-slate-200/80 bg-white/90 backdrop-blur-sm"
    >
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 py-7">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          {/* Left: Brand & short description */}
          <div className="max-w-[420px]">
            <Link to="/" onClick={() => handleLinkClick('home')}>
              <BrandLogo />
            </Link>
            <p className="mt-2.5 text-[13.5px] text-[#64748B] leading-relaxed">
              An AI-powered Smart City Intelligence Platform built for Nagpur,
              India to monitor, predict, and manage urban life efficiently.
            </p>
          </div>

          {/* Right: Simple navigation links & Nagpur contact details */}
          <div className="flex flex-col sm:items-end gap-3">
            <nav aria-label="Footer Navigation" className="flex flex-wrap items-center gap-6">
              {FOOTER_LINKS.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleLinkClick(item.id)}
                  className="text-[14px] font-medium text-[#14213D] hover:text-[#2563EB] transition-colors cursor-pointer"
                >
                  {item.label}
                </button>
              ))}
            </nav>

            <div className="flex flex-wrap items-center gap-4 text-[12.5px] text-[#64748B]">
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-[#2563EB]" />
                Nagpur, Maharashtra, India
              </span>
              <a
                href="mailto:contact@urbanpulse.ai"
                className="inline-flex items-center gap-1.5 hover:text-[#2563EB] transition-colors"
              >
                <Mail className="w-3.5 h-3.5 text-[#2563EB]" />
                contact@urbanpulse.ai
              </a>
            </div>
          </div>
        </div>

        <div className="mt-6 pt-4 border-t border-slate-100 flex flex-col sm:flex-row items-center justify-between gap-2 text-[12.5px] text-[#64748B]">
          <p>© {new Date().getFullYear()} UrbanPulse AI. All rights reserved.</p>
          <p>Smarter City. Better Tomorrow.</p>
        </div>
      </div>
    </footer>
  );
}
