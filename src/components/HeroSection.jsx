import React from 'react';
import { ArrowRight, BarChart3, Brain, MapPin, Play, Sparkles } from 'lucide-react';
import heroCityImg from '../assets/hero-city.jpg';

/**
 * Split Hero section featuring left product narrative & CTAs and right feathered Nagpur smart-city visual.
 */
export default function HeroSection({ onWatchDemo }) {
  return (
    <section
      id="home"
      className="relative overflow-hidden scroll-mt-24 pt-8 pb-10 lg:pt-12 lg:pb-20"
    >
      {/* Desktop Full-Bleed Right City Backdrop */}
      <div className="hidden lg:block absolute inset-y-0 right-0 w-[68%] pointer-events-none select-none">
        <img
          src={heroCityImg}
          alt="Nagpur Smart City skyline with elevated highway and modern urban infrastructure"
          className="w-full h-full object-cover object-[58%_45%]"
        />
        {/* Soft left feather blending seamlessly into the light-blue canvas */}
        <div
          aria-hidden="true"
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(90deg, #F4F8FE 0%, rgba(244,248,254,0.92) 18%, rgba(244,248,254,0.45) 36%, rgba(244,248,254,0) 62%)',
          }}
        />
        {/* Subtle top sky tint & bottom gradient smoothing */}
        <div
          aria-hidden="true"
          className="absolute inset-x-0 top-0 h-24 bg-gradient-to-b from-[#1D4ED8]/18 via-[#F4F8FE]/25 to-transparent"
        />
        <div
          aria-hidden="true"
          className="absolute inset-x-0 bottom-0 h-28 bg-gradient-to-t from-[#F6FAFF] via-[#F6FAFF]/70 to-transparent"
        />
      </div>

      {/* Main Content Container */}
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 relative z-10">
        <div className="grid grid-cols-1 lg:grid-cols-12 items-center gap-8">
          {/* Left Side: Badge, Heading, Subtitle, Description, CTAs */}
          <div className="lg:col-span-6 max-w-[560px]">
            {/* Pill Badge */}
            <div className="inline-flex items-center gap-2 rounded-full bg-[#E8F1FF]/95 border border-[#D3E3FF] px-3.5 py-1.5 shadow-[0_2px_10px_rgba(37,99,235,0.08)] mb-6">
              <span className="w-5 h-5 rounded-full bg-[#2563EB] flex items-center justify-center text-white">
                <Sparkles className="w-3 h-3" />
              </span>
              <span className="text-[13px] font-medium text-[#2563EB] tracking-tight">
                Smart City <span className="mx-1 text-[#60A5FA]">•</span> Powered by AI
              </span>
            </div>

            {/* Main Heading */}
            <h1 className="text-[42px] sm:text-[52px] lg:text-[60px] font-extrabold tracking-[-0.03em] leading-[1.06] text-[#14213D]">
              UrbanPulse <span className="text-[#2563EB]">AI</span>
            </h1>

            {/* Subtitle */}
            <p className="mt-2.5 text-[22px] sm:text-[27px] lg:text-[31px] font-bold tracking-[-0.02em] leading-[1.2] text-[#14213D]">
              Smarter City. <span className="text-[#2563EB]">Better Tomorrow.</span>
            </p>

            {/* Description */}
            <p className="mt-4 text-[15px] sm:text-[16.5px] leading-[1.65] text-[#475569] max-w-[465px]">
              An AI-powered Smart City Intelligence Platform to monitor, predict and
              manage urban life efficiently.
            </p>

            {/* Action Buttons */}
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <a
                href="/dashboard"
                className="inline-flex items-center gap-2.5 bg-[#2563EB] hover:bg-[#1D4ED8] active:scale-[0.98] text-white font-semibold text-[14.5px] px-6 py-3.5 rounded-full shadow-[0_12px_26px_rgba(37,99,235,0.34)] transition-all"
              >
                <BarChart3 className="w-4 h-4 stroke-[2.2]" />
                <span>Explore Dashboard</span>
                <ArrowRight className="w-4 h-4 stroke-[2.2]" />
              </a>

              <button
                type="button"
                onClick={onWatchDemo}
                className="inline-flex items-center gap-2.5 bg-white/95 hover:bg-white active:scale-[0.98] text-[#14213D] font-semibold text-[14.5px] pl-2.5 pr-5 py-2.5 rounded-full border border-slate-200/90 shadow-[0_6px_18px_rgba(20,33,61,0.06)] transition-all cursor-pointer"
              >
                <span className="w-8 h-8 rounded-full bg-[#EBF3FF] flex items-center justify-center text-[#2563EB]">
                  <Play className="w-3.5 h-3.5 fill-current ml-0.5" />
                </span>
                <span>Watch Demo</span>
              </button>
            </div>
          </div>

          {/* Right Side Floating Glass Indicators & Network Arc (Desktop) */}
          <div className="hidden lg:block lg:col-span-6 relative h-[360px] pointer-events-none select-none">
            {/* Subtle AI Network Arc connecting indicators */}
            <svg
              viewBox="0 0 540 340"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
              aria-hidden="true"
              className="absolute inset-0 w-full h-full"
            >
              <path
                d="M150 96 C265 44, 385 52, 470 112"
                stroke="url(#aiArcGrad)"
                strokeWidth="1.4"
                strokeDasharray="4 4"
              />
              <path
                d="M95 190 C215 95, 360 100, 465 182"
                stroke="url(#aiArcGrad)"
                strokeWidth="1.1"
                opacity="0.7"
              />
              <circle cx="226" cy="72" r="2.5" fill="#93C5FD" />
              <circle cx="378" cy="68" r="2.5" fill="#BAE6FD" />
              <defs>
                <linearGradient id="aiArcGrad" x1="95" y1="120" x2="470" y2="120" gradientUnits="userSpaceOnUse">
                  <stop stopColor="#FFFFFF" stopOpacity="0.15" />
                  <stop offset="0.5" stopColor="#FFFFFF" stopOpacity="0.75" />
                  <stop offset="1" stopColor="#93C5FD" stopOpacity="0.25" />
                </linearGradient>
              </defs>
            </svg>

            {/* Floating Indicator 1: Nagpur Smart City */}
            <div className="absolute top-2 left-[18%] bg-[#14213D]/35 backdrop-blur-md border border-white/55 rounded-2xl px-4 py-2.5 shadow-[0_10px_30px_rgba(15,23,42,0.16)] flex items-center gap-3">
              <span className="w-8 h-8 rounded-full bg-white/95 flex items-center justify-center text-[#2563EB] shadow-xs">
                <MapPin className="w-4 h-4 fill-[#2563EB]/15" />
              </span>
              <div className="leading-tight">
                <p className="text-[16px] font-bold text-white drop-shadow-xs">
                  Nagpur
                </p>
                <p className="text-[11.5px] font-medium text-white/95">
                  Smart City
                </p>
              </div>
            </div>

            {/* Floating Indicator 2: AI Powered Insights */}
            <div className="absolute top-6 right-1 bg-[#14213D]/35 backdrop-blur-md border border-white/50 rounded-2xl px-4 py-3.5 shadow-[0_10px_30px_rgba(15,23,42,0.16)] flex flex-col items-center text-center w-[126px]">
              <Brain className="w-9 h-9 text-white stroke-[1.5] mb-1.5 drop-shadow-xs" />
              <p className="text-[11.5px] font-semibold text-white leading-tight drop-shadow-xs">
                AI Powered
                <br />
                Insights
              </p>
            </div>
          </div>

          {/* Mobile & Tablet City Image Showcase */}
          <div className="lg:hidden relative rounded-2xl overflow-hidden shadow-[0_12px_32px_rgba(20,33,61,0.1)] border border-white/70">
            <img
              src={heroCityImg}
              alt="Nagpur Smart City skyline with elevated highway and modern urban infrastructure"
              className="w-full h-[250px] sm:h-[320px] object-cover object-center"
            />
            <div
              aria-hidden="true"
              className="absolute inset-0 bg-gradient-to-t from-slate-900/35 via-transparent to-transparent"
            />
            <div className="absolute top-3 left-3 bg-[#14213D]/40 backdrop-blur-md border border-white/55 rounded-xl px-3.5 py-2 flex items-center gap-2.5">
              <span className="w-7 h-7 rounded-full bg-white/95 flex items-center justify-center text-[#2563EB]">
                <MapPin className="w-3.5 h-3.5" />
              </span>
              <div className="leading-tight">
                <p className="text-[13.5px] font-bold text-white">Nagpur</p>
                <p className="text-[10.5px] text-white/95">Smart City</p>
              </div>
            </div>

            <div className="absolute top-3 right-3 bg-[#14213D]/40 backdrop-blur-md border border-white/50 rounded-xl px-3 py-2 flex items-center gap-2">
              <Brain className="w-5 h-5 text-white stroke-[1.6]" />
              <span className="text-[11px] font-semibold text-white leading-tight">
                AI Powered Insights
              </span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
