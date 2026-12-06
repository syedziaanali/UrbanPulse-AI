import React, { useEffect, useState } from 'react';
import { ArrowRight, BarChart3, CheckCircle2, Play, Pause, Sparkles, X } from 'lucide-react';
import heroCityImg from '../assets/hero-city.jpg';
import visionCityImg from '../assets/vision-city.jpg';

const DEMO_SCENES = [
  {
    id: 'overview',
    title: 'Nagpur Urban Digital Twin',
    duration: '01:15',
    image: heroCityImg,
    caption:
      'Unified spatial command view connecting corridor mobility, air-quality nodes, and municipal utilities across Nagpur.',
    bullets: [
      'Live urban pulse monitoring across city wards',
      'Predictive peak-hour traffic routing signals',
      'Automated cross-department incident alerts',
    ],
  },
  {
    id: 'vision',
    title: 'Our Vision — Smarter & Greener Nagpur',
    duration: '01:45',
    image: visionCityImg,
    caption:
      'Harmonizing Nagpur’s heritage and urban waterways with predictive AI analytics for clean air, efficient water conservation, and sustainable growth.',
    bullets: [
      'Sustainable resource conservation forecasting',
      'Proactive urban water & waste optimization',
      'Citizen-first AI City Assistant insights',
    ],
  },
];

/**
 * Interactive Demo & Vision modal triggered from "Watch Demo", the navbar "Demo" link, or "Our Vision".
 */
export default function DemoModal({ isOpen, onClose }) {
  const [activeSceneIndex, setActiveSceneIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(true);

  useEffect(() => {
    if (!isOpen) return undefined;
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const scene = DEMO_SCENES[activeSceneIndex];

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="demo-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#14213D]/55 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="w-full max-w-[780px] bg-white rounded-3xl shadow-[0_24px_64px_rgba(20,33,61,0.28)] border border-slate-100 overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <div className="flex items-center gap-2.5">
            <span className="w-7 h-7 rounded-full bg-[#EEF4FF] text-[#2563EB] flex items-center justify-center">
              <Sparkles className="w-4 h-4" />
            </span>
            <div>
              <h3
                id="demo-modal-title"
                className="text-[16px] font-bold text-[#14213D]"
              >
                UrbanPulse AI — Platform Demo
              </h3>
              <p className="text-[12px] text-[#64748B]">
                Nagpur Smart City Intelligence Walkthrough
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close demo preview"
            className="w-9 h-9 rounded-full bg-slate-100 hover:bg-slate-200 text-[#14213D] flex items-center justify-center transition-colors cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Scene Switcher */}
        <div className="px-6 pt-4 flex flex-wrap gap-2">
          {DEMO_SCENES.map((item, idx) => (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                setActiveSceneIndex(idx);
                setIsPlaying(true);
              }}
              className={`px-3.5 py-1.5 rounded-full text-[12.5px] font-semibold transition-colors cursor-pointer ${
                activeSceneIndex === idx
                  ? 'bg-[#2563EB] text-white'
                  : 'bg-[#F4F7FC] text-[#475569] hover:text-[#14213D]'
              }`}
            >
              {item.title}
            </button>
          ))}
        </div>

        {/* Visual Preview Frame */}
        <div className="p-6">
          <div className="relative aspect-[16/9] rounded-2xl overflow-hidden bg-slate-900 shadow-inner">
            <img
              src={scene.image}
              alt={scene.title}
              className="w-full h-full object-cover opacity-90"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-slate-950/75 via-slate-900/15 to-transparent" />

            <div className="absolute top-3.5 left-3.5 inline-flex items-center gap-2 px-3 py-1 rounded-full bg-black/40 backdrop-blur-md border border-white/25 text-white text-[12px] font-medium">
              <span
                className={`w-2 h-2 rounded-full ${
                  isPlaying ? 'bg-[#22C55E]' : 'bg-amber-400'
                }`}
              />
              {isPlaying ? 'Interactive Preview Active' : 'Preview Paused'}
            </div>

            <div className="absolute inset-x-4 bottom-4 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={() => setIsPlaying((prev) => !prev)}
                  aria-label={isPlaying ? 'Pause walkthrough' : 'Play walkthrough'}
                  className="w-10 h-10 rounded-full bg-[#2563EB] hover:bg-[#1D4ED8] text-white flex items-center justify-center shadow-lg transition-colors cursor-pointer"
                >
                  {isPlaying ? (
                    <Pause className="w-4 h-4" />
                  ) : (
                    <Play className="w-4 h-4 fill-current ml-0.5" />
                  )}
                </button>
                <div>
                  <p className="text-white font-semibold text-[14.5px]">
                    {scene.title}
                  </p>
                  <p className="text-white/75 text-[12px]">
                    Nagpur Smart City Showcase • {scene.duration}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <p className="mt-4 text-[14px] text-[#475569] leading-relaxed">
            {scene.caption}
          </p>

          <ul className="mt-3 grid grid-cols-1 sm:grid-cols-3 gap-2.5">
            {scene.bullets.map((bullet) => (
              <li
                key={bullet}
                className="flex items-start gap-2 bg-[#F8FAFF] border border-slate-100 rounded-xl p-2.5 text-[12.5px] text-[#14213D]"
              >
                <CheckCircle2 className="w-4 h-4 text-[#22A06B] shrink-0 mt-0.5" />
                <span>{bullet}</span>
              </li>
            ))}
          </ul>

          <div className="mt-6 flex flex-wrap items-center justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2.5 rounded-full text-[13.5px] font-semibold text-[#475569] hover:text-[#14213D] hover:bg-slate-100 transition-colors cursor-pointer"
            >
              Close
            </button>
            <a
              href="/dashboard"
              onClick={onClose}
              className="inline-flex items-center gap-2 bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-[13.5px] font-semibold px-5 py-2.5 rounded-full shadow-[0_8px_20px_rgba(37,99,235,0.28)] transition-all"
            >
              <BarChart3 className="w-4 h-4" />
              <span>Explore Dashboard</span>
              <ArrowRight className="w-4 h-4" />
            </a>
          </div>
        </div>
      </div>
    </div>
  );
}
