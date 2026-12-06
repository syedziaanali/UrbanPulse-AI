import React from 'react';

/**
 * UrbanPulse AI brand mark with stylized blue smart-city skyline icon and wordmark.
 */
export default function BrandLogo({ className = '' }) {
  return (
    <div className={`inline-flex items-center gap-2.5 select-none ${className}`}>
      <svg
        width="38"
        height="26"
        viewBox="0 0 42 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        className="shrink-0"
      >
        <path
          d="M2 25.5H40"
          stroke="#2563EB"
          strokeWidth="1.6"
          strokeLinecap="round"
        />
        <rect x="4" y="18" width="4" height="7.5" rx="0.5" stroke="#2563EB" strokeWidth="1.4" />
        <rect x="9.5" y="13" width="4.5" height="12.5" rx="0.5" stroke="#2563EB" strokeWidth="1.4" />
        <path d="M11 16H12.5M11 19H12.5M11 22H12.5" stroke="#2563EB" strokeWidth="1.2" strokeLinecap="round" />
        <rect x="15.5" y="7" width="5.5" height="18.5" rx="0.6" fill="#2563EB" fillOpacity="0.14" stroke="#2563EB" strokeWidth="1.5" />
        <path d="M18.25 3V7" stroke="#2563EB" strokeWidth="1.5" strokeLinecap="round" />
        <path d="M17.2 10.5H19.3M17.2 13.8H19.3M17.2 17.1H19.3M17.2 20.4H19.3" stroke="#2563EB" strokeWidth="1.3" strokeLinecap="round" />
        <rect x="22.5" y="10.5" width="5" height="15" rx="0.5" stroke="#2563EB" strokeWidth="1.4" />
        <path d="M24 14H26M24 17.5H26M24 21H26" stroke="#2563EB" strokeWidth="1.2" strokeLinecap="round" />
        <rect x="29" y="15.5" width="4.5" height="10" rx="0.5" stroke="#2563EB" strokeWidth="1.4" />
        <rect x="35" y="19" width="3.5" height="6.5" rx="0.5" stroke="#2563EB" strokeWidth="1.4" />
      </svg>
      <span className="text-[19px] font-bold tracking-tight text-[#14213D]">
        UrbanPulse <span className="text-[#2563EB]">AI</span>
      </span>
    </div>
  );
}
