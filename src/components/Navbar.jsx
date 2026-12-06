import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LogIn, LogOut, Menu, User, UserPlus, X } from 'lucide-react';
import BrandLogo from './BrandLogo';
import { NAV_ITEMS } from '../data/cityData';
import { useAuth } from '../context/AuthContext';

/**
 * Sticky rounded white navigation bar with Home, Features, About, Demo, Contact, Sign Up, and Login.
 */
export default function Navbar({ activeSection = 'home', onWatchDemo }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  const handleNavClick = (itemId) => {
    setMobileOpen(false);

    if (itemId === 'demo') {
      if (location.pathname !== '/') {
        navigate('/', { state: { openDemo: true } });
      } else {
        onWatchDemo?.();
      }
      return;
    }

    if (location.pathname !== '/') {
      navigate(`/#${itemId}`);
      return;
    }

    const target = document.getElementById(itemId);
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  };

  const firstName = user?.name?.split(' ')[0] || 'User';

  return (
    <header className="sticky top-0 z-40 pt-3 px-4 sm:px-6">
      <div className="max-w-[1280px] mx-auto">
        <nav
          aria-label="Primary Navigation"
          className="bg-white/95 backdrop-blur-md rounded-2xl border border-slate-100/90 shadow-[0_6px_28px_rgba(20,33,61,0.06)] px-4 sm:px-7 h-[64px] flex items-center justify-between"
        >
          {/* Left: Brand Logo */}
          <Link
            to="/"
            onClick={() => handleNavClick('home')}
            className="focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]/40 rounded-lg"
          >
            <BrandLogo />
          </Link>

          {/* Center: Desktop Nav Links */}
          <ul className="hidden md:flex items-center gap-6 lg:gap-9">
            {NAV_ITEMS.map((item) => {
              const isActive =
                location.pathname === '/' && activeSection === item.id;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => handleNavClick(item.id)}
                    className={`relative py-1.5 text-[14.5px] font-medium transition-colors cursor-pointer focus:outline-none focus-visible:text-[#2563EB] ${
                      isActive
                        ? 'text-[#2563EB] font-semibold'
                        : 'text-[#1E293B] hover:text-[#2563EB]'
                    }`}
                  >
                    {item.label}
                    {isActive && (
                      <span
                        aria-hidden="true"
                        className="absolute bottom-0 left-0 right-0 h-[2px] bg-[#2563EB] rounded-full"
                      />
                    )}
                  </button>
                </li>
              );
            })}
          </ul>

          {/* Right: Sign Up + Login CTAs (or active user session) */}
          <div className="flex items-center gap-2.5">
            {user ? (
              <div className="hidden sm:flex items-center gap-2">
                <a
                  href="/dashboard"
                  className="inline-flex items-center gap-2 bg-[#EEF4FF] hover:bg-[#E0ECFF] text-[#14213D] border border-[#D4E4FF] text-[13.5px] font-semibold px-4 py-2 rounded-full transition-colors"
                >
                  <User className="w-3.5 h-3.5 text-[#2563EB]" />
                  <span>{firstName}</span>
                </a>
                <a
                  href="/logout"
                  aria-label="Logout"
                  className="inline-flex items-center gap-1.5 bg-white hover:bg-slate-50 text-[#475569] hover:text-[#14213D] border border-slate-200 text-[13.5px] font-semibold px-3.5 py-2 rounded-full transition-colors cursor-pointer"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span>Logout</span>
                </a>
              </div>
            ) : (
              <div className="hidden sm:flex items-center gap-2.5">
                <a
                  href="/signup"
                  className="inline-flex items-center gap-1.5 bg-[#EEF4FF]/90 hover:bg-[#E0ECFF] active:scale-[0.98] text-[#2563EB] border border-[#2563EB]/20 text-[13.5px] font-semibold px-4 py-2.5 rounded-full transition-all"
                >
                  <UserPlus className="w-4 h-4 stroke-[2.1]" />
                  <span>Sign Up</span>
                </a>
                <a
                  href="/login"
                  className="inline-flex items-center gap-2 bg-[#2563EB] hover:bg-[#1D4ED8] active:scale-[0.98] text-white text-[13.5px] font-semibold px-5 py-2.5 rounded-full shadow-[0_6px_18px_rgba(37,99,235,0.28)] transition-all"
                >
                  <LogIn className="w-4 h-4 stroke-[2.2]" />
                  <span>Login</span>
                </a>
              </div>
            )}

            <button
              type="button"
              onClick={() => setMobileOpen((prev) => !prev)}
              aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
              aria-expanded={mobileOpen}
              className="md:hidden inline-flex items-center justify-center w-10 h-10 rounded-xl border border-slate-200/80 text-[#14213D] hover:bg-slate-50 transition-colors cursor-pointer"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </nav>

        {/* Mobile Drawer */}
        {mobileOpen && (
          <div className="md:hidden mt-2 bg-white/98 backdrop-blur-md rounded-2xl border border-slate-100 shadow-[0_12px_32px_rgba(20,33,61,0.1)] p-4 space-y-1">
            {NAV_ITEMS.map((item) => {
              const isActive =
                location.pathname === '/' && activeSection === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => handleNavClick(item.id)}
                  className={`w-full text-left px-3.5 py-2.5 rounded-xl text-[14.5px] font-medium transition-colors cursor-pointer ${
                    isActive
                      ? 'bg-[#EEF4FF] text-[#2563EB] font-semibold'
                      : 'text-[#14213D] hover:bg-slate-50'
                  }`}
                >
                  {item.label}
                </button>
              );
            })}
            <div className="pt-2 border-t border-slate-100 sm:hidden flex flex-col gap-2">
              {user ? (
                <>
                  <a
                    href="/dashboard"
                    onClick={() => setMobileOpen(false)}
                    className="w-full inline-flex items-center justify-center gap-2 bg-[#EEF4FF] text-[#14213D] text-[14px] font-semibold px-5 py-2.5 rounded-full"
                  >
                    <User className="w-4 h-4 text-[#2563EB]" />
                    <span>{user.name} (Dashboard)</span>
                  </a>
                  <a
                    href="/logout"
                    onClick={() => setMobileOpen(false)}
                    className="w-full inline-flex items-center justify-center gap-2 border border-slate-200 text-[#475569] text-[14px] font-semibold px-5 py-2.5 rounded-full cursor-pointer"
                  >
                    <LogOut className="w-4 h-4" />
                    <span>Logout</span>
                  </a>
                </>
              ) : (
                <div className="grid grid-cols-2 gap-2">
                  <a
                    href="/signup"
                    onClick={() => setMobileOpen(false)}
                    className="inline-flex items-center justify-center gap-1.5 bg-[#EEF4FF] text-[#2563EB] border border-[#2563EB]/20 text-[14px] font-semibold px-4 py-2.5 rounded-full transition-colors"
                  >
                    <UserPlus className="w-4 h-4" />
                    <span>Sign Up</span>
                  </a>
                  <a
                    href="/login"
                    onClick={() => setMobileOpen(false)}
                    className="inline-flex items-center justify-center gap-1.5 bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-[14px] font-semibold px-4 py-2.5 rounded-full transition-colors"
                  >
                    <LogIn className="w-4 h-4" />
                    <span>Login</span>
                  </a>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </header>
  );
}
