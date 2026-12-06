import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowLeft, Eye, EyeOff, UserPlus } from 'lucide-react';
import BrandLogo from '../components/BrandLogo';
import { useAuth } from '../context/AuthContext';

const ROLES = [
  'Urban Planner',
  'Traffic Operations',
  'Environmental Analyst',
  'Civic Administrator',
  'Citizen',
];

/**
 * Working Sign Up page for UrbanPulse AI with validation and local account persistence.
 */
export default function SignupPage() {
  const navigate = useNavigate();
  const { signup } = useAuth();

  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState(ROLES[0]);
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    setError('');

    if (name.trim().length < 2) {
      setError('Please enter your full name (at least 2 characters).');
      return;
    }

    if (password.length < 6) {
      setError('Password must be at least 6 characters long.');
      return;
    }

    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    const result = signup({ name, email, role, password });
    if (!result.ok) {
      setError(result.error);
      return;
    }

    navigate('/dashboard');
  };

  return (
    <div className="min-h-screen flex flex-col justify-between bg-[#F5F8FE] px-4 py-8">
      <div className="max-w-[460px] w-full mx-auto">
        <Link
          to="/"
          className="inline-flex items-center gap-2 text-[14px] font-medium text-[#475569] hover:text-[#2563EB] transition-colors mb-6"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to UrbanPulse AI</span>
        </Link>

        <div className="bg-white rounded-3xl border border-slate-100 shadow-[0_14px_40px_rgba(20,33,61,0.07)] p-8">
          <div className="mb-6">
            <BrandLogo />
            <h1 className="mt-5 text-[24px] font-extrabold text-[#14213D] tracking-tight">
              Create your account
            </h1>
            <p className="mt-1.5 text-[14px] text-[#64748B]">
              Join the Nagpur Smart City Intelligence Platform.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="signup-name"
                className="block text-[13px] font-semibold text-[#14213D] mb-1.5"
              >
                Full Name
              </label>
              <input
                id="signup-name"
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Aarav Deshmukh"
                className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-[14px] text-[#14213D] placeholder:text-slate-400 focus:outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-[#2563EB]/15"
              />
            </div>

            <div>
              <label
                htmlFor="signup-email"
                className="block text-[13px] font-semibold text-[#14213D] mb-1.5"
              >
                Work Email
              </label>
              <input
                id="signup-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="aarav@nagpur-smartcity.in"
                className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-[14px] text-[#14213D] placeholder:text-slate-400 focus:outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-[#2563EB]/15"
              />
            </div>

            <div>
              <label
                htmlFor="signup-role"
                className="block text-[13px] font-semibold text-[#14213D] mb-1.5"
              >
                Department / Role
              </label>
              <select
                id="signup-role"
                value={role}
                onChange={(e) => setRole(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-[14px] text-[#14213D] focus:outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-[#2563EB]/15"
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="signup-password"
                className="block text-[13px] font-semibold text-[#14213D] mb-1.5"
              >
                Password
              </label>
              <div className="relative">
                <input
                  id="signup-password"
                  type={showPassword ? 'text' : 'password'}
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="w-full rounded-xl border border-slate-200 px-4 py-2.5 pr-10 text-[14px] text-[#14213D] placeholder:text-slate-400 focus:outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-[#2563EB]/15"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-[#14213D] cursor-pointer"
                >
                  {showPassword ? (
                    <EyeOff className="w-4 h-4" />
                  ) : (
                    <Eye className="w-4 h-4" />
                  )}
                </button>
              </div>
            </div>

            <div>
              <label
                htmlFor="signup-confirm"
                className="block text-[13px] font-semibold text-[#14213D] mb-1.5"
              >
                Confirm Password
              </label>
              <input
                id="signup-confirm"
                type={showPassword ? 'text' : 'password'}
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter password"
                className="w-full rounded-xl border border-slate-200 px-4 py-2.5 text-[14px] text-[#14213D] placeholder:text-slate-400 focus:outline-none focus:border-[#2563EB] focus:ring-2 focus:ring-[#2563EB]/15"
              />
            </div>

            {error && (
              <div
                role="alert"
                className="rounded-xl bg-red-50 border border-red-200 p-3 text-[13px] text-red-700"
              >
                {error}
              </div>
            )}

            <button
              type="submit"
              className="w-full inline-flex items-center justify-center gap-2 bg-[#2563EB] hover:bg-[#1D4ED8] active:scale-[0.99] text-white font-semibold text-[14.5px] py-3 rounded-full shadow-[0_8px_20px_rgba(37,99,235,0.28)] transition-all cursor-pointer"
            >
              <UserPlus className="w-4 h-4" />
              <span>Sign Up</span>
            </button>
          </form>

          <p className="mt-6 text-center text-[13.5px] text-[#64748B]">
            Already have an account?{' '}
            <Link
              to="/login"
              className="font-semibold text-[#2563EB] hover:underline"
            >
              Login
            </Link>
          </p>
        </div>
      </div>

      <p className="text-center text-[12.5px] text-[#64748B] mt-8">
        © {new Date().getFullYear()} UrbanPulse AI • Nagpur, India
      </p>
    </div>
  );
}
