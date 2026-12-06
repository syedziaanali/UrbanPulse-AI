import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bell,
  Car,
  Cpu,
  Droplet,
  Leaf,
  Recycle,
} from 'lucide-react';
import { FEATURES } from '../data/cityData';

const ICON_MAP = {
  Car,
  Leaf,
  Recycle,
  Droplet,
  Bell,
  Cpu,
};

/**
 * Six horizontal smart-city intelligence feature cards matching the reference row layout.
 */
export default function FeaturesSection() {
  return (
    <section
      id="features"
      aria-label="UrbanPulse AI Core Capabilities"
      className="relative z-20 scroll-mt-24 -mt-2 lg:-mt-10 pb-10 lg:pb-14"
    >
      <div className="max-w-[1280px] mx-auto px-4 sm:px-6">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3.5">
          {FEATURES.map((feature) => {
            const IconComponent = ICON_MAP[feature.iconName] || Car;
            return (
              <Link
                key={feature.slug}
                to={`/features/${feature.slug}`}
                className="group bg-white/95 backdrop-blur-sm rounded-2xl border border-slate-100/95 p-4 shadow-[0_8px_24px_rgba(20,33,61,0.045)] hover:shadow-[0_14px_30px_rgba(37,99,235,0.1)] hover:-translate-y-1 hover:border-[#2563EB]/30 transition-all duration-200 flex flex-col justify-between min-h-[144px]"
              >
                <div>
                  <div
                    className={`w-11 h-11 rounded-xl flex items-center justify-center mb-3.5 transition-transform duration-200 group-hover:scale-105 ${feature.iconBg} ${feature.iconColor}`}
                  >
                    <IconComponent className="w-5 h-5 stroke-[1.9]" />
                  </div>
                  <h2 className="text-[13.5px] xl:text-[14px] font-bold text-[#14213D] leading-snug tracking-[-0.02em] group-hover:text-[#2563EB] transition-colors">
                    {feature.title}
                  </h2>
                </div>

                <div className="mt-2.5 flex items-end justify-between gap-2">
                  <p className="text-[12px] text-[#64748B] leading-snug">
                    {feature.description}
                  </p>
                  <ArrowRight
                    aria-hidden="true"
                    className="w-3.5 h-3.5 text-[#2563EB] shrink-0 transition-transform duration-200 group-hover:translate-x-0.5"
                  />
                </div>
              </Link>
            );
          })}
        </div>
      </div>
    </section>
  );
}
