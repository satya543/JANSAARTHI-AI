import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ShieldAlert, Lock, Loader2, ArrowRight } from 'lucide-react';
import toast from 'react-hot-toast';
import Navbar from '../components/Navbar';
import { useAuth } from '../context/AuthContext';

export default function AdminLoginPage() {
  const navigate = useNavigate();
  const { adminLogin } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await adminLogin({ email, password });
      toast.success('Authenticated as JANSAARTHI-AI Administrator');
      navigate('/admin/monitoring');
    } catch (err) {
      setError(err?.message || 'Administrator authentication failed or insufficient privileges.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F9FC] text-[#1E293B]">
      <Navbar />
      <main className="flex-1 flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-md rounded-3xl border border-[#10243A]/20 bg-white p-8 shadow-lg">
          <div className="flex items-center gap-3">
            <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#10243A] text-[#A9DCC7]">
              <ShieldAlert className="h-5 w-5" />
            </span>
            <div>
              <span className="text-[11px] font-bold uppercase tracking-[0.18em] text-[#245B9B]">
                Restricted Operations
              </span>
              <h1 className="font-display text-2xl text-[#10243A]">Administrator Sign In</h1>
            </div>
          </div>

          <p className="mt-3 text-xs leading-relaxed text-[#607184]">
            Access to Prometheus, Grafana Cloud telemetry, Gemini token analytics, and audit logs is
            enforced server-side. Ordinary citizen accounts are denied.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label htmlFor="admin-email" className="block text-xs font-semibold text-[#10243A] mb-1">
                Administrator Email
              </label>
              <input
                id="admin-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="admin@jansaarthi.in"
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="admin-password" className="block text-xs font-semibold text-[#10243A] mb-1">
                Password
              </label>
              <input
                id="admin-password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm"
              />
            </div>

            {error && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-700" role="alert">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full inline-flex items-center justify-center gap-2 rounded-full bg-[#10243A] py-3 text-sm font-semibold text-[#F5F9FC] hover:bg-[#245B9B] disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Lock className="h-4 w-4" />}
              <span>{loading ? 'Verifying Admin Role…' : 'Sign In to Monitoring Console'}</span>
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <div className="mt-5 text-center text-xs text-[#607184]">
            <Link to="/login" className="hover:underline">Citizen Login</Link>
          </div>
        </div>
      </main>
    </div>
  );
}
