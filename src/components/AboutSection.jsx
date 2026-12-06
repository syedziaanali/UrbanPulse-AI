import React from 'react';
import { Building2, Leaf, Play, TrendingUp } from 'lucide-react';
import { ABOUT_CAPABILITIES } from '../data/cityData';
import visionCityImg from '../assets/vision-city.jpg';

const ABOUT_ICONS = {
  Building2,
  TrendingUp,
  Leaf,
};

/**
 * Clean 3-column About UrbanPulse AI section with highlights and right-side Vision preview card.
 */
export default function AboutSection({ onWatchDemo }) {
  return (
    <section
      id="about"
      className="relative overflow-hidden scroll-mt-24 py-12 lg:py-16"
    >
      {/* Subtle decorative pale-blue accent circle on the left edge */}
      <div
        aria-hidden="true"
        className="hidden md:block absolute -left-24 top-4 w-56 h-56 rounded-full bg-[#DCEAFF]/45 pointer-events-none"
      />

      <div className="max-w-[1280px] mx-auto px-4 sm:px-6 relative z-10">
        <div className="grid grid-cols-1 lg:grid-cols-[1.15fr_0.95fr_0.9fr] items-center gap-8 lg:gap-8">
          {/* Left Column: Label, Headline, Description */}
          <div>
            <div className="inline-flex items-center gap-2.5 text-[13px] font-semibold text-[#2563EB] mb-3">
              <span className="w-5 h-[2px] bg-[#2563EB] rounded-full" />
              <span>About UrbanPulse AI</span>
            </div>

            <h2 className="text-[28px] sm:text-[32px] font-extrabold leading-[1.18] tracking-[-0.02em] text-[#14213D]">
              Building a Smarter,
              <br />
              <span className="text-[#22A06B]">Greener</span> and Safer City
            </h2>

            <p className="mt-3.5 text-[14.5px] leading-[1.65] text-[#475569] max-w-[440px]">
              Using the power of Artificial Intelligence and Data Analytics,
              UrbanPulse AI helps build a sustainable and efficient smart city
              for future generations.
            </p>
          </div>

          {/* Middle Column: 3 Horizontal Capabilities with Vertical Dividers */}
          <div>
            <div className="grid grid-cols-3 divide-x divide-slate-200/90 py-2">
              {ABOUT_CAPABILITIES.map((cap) => {
                const IconComp = ABOUT_ICONS[cap.iconName] || Building2;
                return (
                  <div
                    key={cap.title}
                    className="flex flex-col items-center text-center px-2 sm:px-3"
                  >
                    <div
                      className={`w-10 h-10 rounded-xl flex items-center justify-center mb-2.5 ${cap.iconColor}`}
                    >
                      <IconComp className="w-7 h-7 stroke-[1.7]" />
                    </div>
                    <p className="text-[12.5px] sm:text-[13px] font-semibold text-[#14213D] leading-snug max-w-[96px]">
                      {cap.title}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Right Column: Vision Video Card */}
          <div id="demo">
            <button
              type="button"
              onClick={onWatchDemo}
              aria-label="Play Our Vision demo walkthrough"
              className="group relative w-full aspect-[16/9] rounded-2xl overflow-hidden shadow-[0_14px_32px_rgba(20,33,61,0.14)] border border-white/80 block text-left cursor-pointer focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB]"
            >
              <img
                src={visionCityImg}
                alt="Nagpur urban waterway and heritage monument representing our smart city vision"
                className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
              />
              <div
                aria-hidden="true"
                className="absolute inset-0 bg-gradient-to-t from-slate-950/65 via-slate-900/10 to-transparent"
              />
              <div className="absolute left-4 bottom-4 flex items-center gap-3">
                <span className="w-10 h-10 rounded-full bg-black/35 backdrop-blur-md border border-white/80 flex items-center justify-center text-white transition-all duration-200 group-hover:scale-110 group-hover:bg-[#2563EB] group-hover:border-[#2563EB]">
                  <Play className="w-4 h-4 fill-current ml-0.5" />
                </span>
                <span className="text-white font-semibold text-[15px] tracking-tight drop-shadow-xs">
                  Our Vision
                </span>
              </div>
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
