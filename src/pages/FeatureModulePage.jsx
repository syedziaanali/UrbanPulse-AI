import React from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  BarChart3,
  Bell,
  Car,
  CheckCircle2,
  Cpu,
  Droplet,
  Leaf,
  Recycle,
} from 'lucide-react';
import BrandLogo from '../components/BrandLogo';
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
 * Clean placeholder module route for each of the six UrbanPulse AI capabilities.
 */
export default function FeatureModulePage() {
  const { slug } = useParams();
  const feature = FEATURES.find((item) => item.slug === slug) || FEATURES[0];
  const IconComponent = ICON_MAP[feature.iconName] || Car;

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F8FE]">
      <header className="px-4 sm:px-6 pt-4">
        <div className="max-w-[1160px] mx-auto bg-white/95 rounded-2xl border border-slate-100 shadow-[0_6px_24px_rgba(20,33,61,0.05)] px-6 h-[64px] flex items-center justify-between">
          <Link to="/">
            <BrandLogo />
          </Link>
          <div className="flex items-center gap-2.5">
            <Link
              to="/"
              className="inline-flex items-center gap-2 text-[14px] font-medium text-[#14213D] hover:text-[#2563EB] transition-colors mr-1"
            >
              <ArrowLeft className="w-4 h-4" />
              <span className="hidden sm:inline">Back to Home</span>
            </Link>
            <a
              href="/signup"
              className="hidden sm:inline-flex items-center bg-[#EEF4FF] hover:bg-[#E0ECFF] text-[#2563EB] border border-[#2563EB]/20 text-[13.5px] font-semibold px-4 py-2 rounded-full transition-colors"
            >
              Sign Up
            </a>
            <a
              href="/dashboard"
              className="inline-flex items-center gap-1.5 bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-[13.5px] font-semibold px-4 py-2 rounded-full transition-colors"
            >
              <BarChart3 className="w-4 h-4" />
              <span>Dashboard</span>
            </a>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-[960px] w-full mx-auto px-4 sm:px-6 py-12">
        <div className="bg-white rounded-3xl border border-slate-100 shadow-[0_12px_36px_rgba(20,33,61,0.06)] p-8 sm:p-10">
          <div
            className={`w-14 h-14 rounded-2xl flex items-center justify-center mb-5 ${feature.iconBg} ${feature.iconColor}`}
          >
            <IconComponent className="w-7 h-7 stroke-[1.9]" />
          </div>

          <p className="text-[12.5px] font-semibold uppercase tracking-wider text-[#2563EB]">
            UrbanPulse AI Module • Nagpur
          </p>
          <h1 className="mt-1.5 text-[28px] sm:text-[34px] font-extrabold text-[#14213D] tracking-tight">
            {feature.title}
          </h1>
          <p className="mt-3 text-[15.5px] text-[#475569] leading-relaxed max-w-[650px]">
            {feature.summary}
          </p>

          <div className="mt-7 grid grid-cols-1 sm:grid-cols-3 gap-3.5">
            {feature.highlights.map((item) => (
              <div
                key={item}
                className="rounded-2xl border border-slate-100 bg-[#F9FBFF] p-4 flex items-start gap-2.5"
              >
                <CheckCircle2 className="w-4 h-4 text-[#22A06B] shrink-0 mt-0.5" />
                <span className="text-[13.5px] text-[#14213D] font-medium leading-snug">
                  {item}
                </span>
              </div>
            ))}
          </div>

          <div className="mt-8 pt-6 border-t border-slate-100 flex flex-wrap items-center justify-between gap-4">
            <span className="text-[13px] text-[#64748B]">
              Clean module placeholder route — ready for live telemetry integration.
            </span>
            <div className="flex flex-wrap gap-2">
              {FEATURES.map((item) => (
                <Link
                  key={item.slug}
                  to={`/features/${item.slug}`}
                  className={`px-3 py-1.5 rounded-full text-[12px] font-semibold transition-colors ${
                    item.slug === feature.slug
                      ? 'bg-[#2563EB] text-white'
                      : 'bg-slate-100 text-[#475569] hover:text-[#14213D]'
                  }`}
                >
                  {item.title}
                </Link>
              ))}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
