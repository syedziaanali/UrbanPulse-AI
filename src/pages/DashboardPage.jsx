import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowRight,
  BarChart3,
  LogIn,
  LogOut,
  MapPin,
  User,
  UserPlus,
} from 'lucide-react';
import BrandLogo from '../components/BrandLogo';
import { FEATURES } from '../data/cityData';
import { useAuth } from '../context/AuthContext';

/**
 * Clean Dashboard workspace route reflecting signed-in user session and linking to the 6 module routes.
 */
export default function DashboardPage() {
  const { user, logout } = useAuth();

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F8FE]">
      <header className="px-4 sm:px-6 pt-4">
        <div className="max-w-[1160px] mx-auto bg-white/95 rounded-2xl border border-slate-100 shadow-[0_6px_24px_rgba(20,33,61,0.05)] px-6 h-[64px] flex items-center justify-between gap-4">
          <Link to="/">
            <BrandLogo />
          </Link>
          <div className="flex items-center gap-3">
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-[14px] font-medium text-[#14213D] hover:text-[#2563EB] transition-colors"
            >
              <ArrowLeft className="w-4 h-4" />
              <span className="hidden sm:inline">Back to Home</span>
            </Link>

            {user ? (
              <div className="flex items-center gap-2">
                <span className="hidden md:inline-flex items-center gap-1.5 bg-[#EEF4FF] text-[#14213D] border border-[#D4E4FF] text-[13px] font-semibold px-3.5 py-1.5 rounded-full">
                  <User className="w-3.5 h-3.5 text-[#2563EB]" />
                  {user.name}
                </span>
                <button
                  type="button"
                  onClick={logout}
                  className="inline-flex items-center gap-1.5 border border-slate-200 hover:bg-slate-50 text-[#475569] text-[13.5px] font-semibold px-3.5 py-2 rounded-full transition-colors cursor-pointer"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span>Logout</span>
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link
                  to="/signup"
                  className="inline-flex items-center gap-1.5 bg-[#EEF4FF] hover:bg-[#E0ECFF] text-[#2563EB] border border-[#2563EB]/20 text-[13.5px] font-semibold px-4 py-2 rounded-full transition-colors"
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  <span>Sign Up</span>
                </Link>
                <Link
                  to="/login"
                  className="inline-flex items-center gap-1.5 bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-[13.5px] font-semibold px-4 py-2 rounded-full transition-colors"
                >
                  <LogIn className="w-3.5 h-3.5" />
                  <span>Login</span>
                </Link>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-[1160px] w-full mx-auto px-4 sm:px-6 py-12">
        <div className="bg-white rounded-3xl border border-slate-100 shadow-[0_12px_36px_rgba(20,33,61,0.06)] p-8 sm:p-10">
          <div className="inline-flex items-center gap-2 rounded-full bg-[#EEF4FF] border border-[#D4E4FF] px-3.5 py-1 text-[12.5px] font-semibold text-[#2563EB] mb-4">
            <BarChart3 className="w-3.5 h-3.5" />
            <span>
              {user ? `Signed in as ${user.role}` : 'Dashboard Placeholder Route'}
            </span>
          </div>

          <h1 className="text-[28px] sm:text-[34px] font-extrabold text-[#14213D] tracking-tight">
            {user
              ? `Welcome, ${user.name}`
              : 'UrbanPulse AI Command Workspace'}
          </h1>
          <p className="mt-2 text-[15px] text-[#475569] max-w-[640px] leading-relaxed">
            {user
              ? `Signed in with ${user.email}. Your Nagpur Smart City workspace is ready—select any platform capability below to explore its module route.`
              : 'This clean placeholder route is ready for your Nagpur Smart City analytics modules. Select any platform capability below to view its dedicated module route.'}
          </p>

          <div className="mt-3 inline-flex items-center gap-1.5 text-[13px] font-medium text-[#64748B]">
            <MapPin className="w-4 h-4 text-[#2563EB]" />
            <span>Primary Deployment Region: Nagpur, India</span>
          </div>

          <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {FEATURES.map((feature) => (
              <Link
                key={feature.slug}
                to={`/features/${feature.slug}`}
                className="group rounded-2xl border border-slate-200/80 bg-[#F9FBFF] hover:bg-white hover:border-[#2563EB]/35 p-5 transition-all flex items-center justify-between gap-3"
              >
                <div>
                  <h2 className="text-[15px] font-bold text-[#14213D] group-hover:text-[#2563EB] transition-colors">
                    {feature.title}
                  </h2>
                  <p className="text-[13px] text-[#64748B] mt-0.5">
                    {feature.description}
                  </p>
                </div>
                <ArrowRight className="w-4 h-4 text-[#2563EB] shrink-0 transition-transform group-hover:translate-x-0.5" />
              </Link>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
}
