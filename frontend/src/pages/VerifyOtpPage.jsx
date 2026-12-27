import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { CheckCircle2, Loader2, MailCheck, RefreshCw, ShieldCheck, AlertCircle } from 'lucide-react';
import toast from 'react-hot-toast';
import Navbar from '../components/Navbar';
import { authService } from '../services/domainServices';
import { useAuth } from '../context/AuthContext';

function maskEmail(email = '') {
  const [local, domain] = email.split('@');
  if (!local || !domain) return email;
  const visible = local.slice(0, 2);
  return `${visible}${'*'.repeat(Math.max(2, local.length - 2))}@${domain}`;
}

export default function VerifyOtpPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { completeOtpAuth } = useAuth();
  const state = location.state || {};
  const email = state.email || '';
  const purpose = state.purpose || 'login';

  const [digits, setDigits] = useState(['', '', '', '', '', '']);
  const [secondsLeft, setSecondsLeft] = useState(state.expiresIn || 300);
  const [resendCooldown, setResendCooldown] = useState(state.resendCooldown || 60);
  const [verifying, setVerifying] = useState(false);
  const [verified, setVerified] = useState(false);
  const [errorMsg, setErrorMsg] = useState('');
  const inputRefs = useRef([]);

  useEffect(() => {
    const timer = setInterval(() => {
      setSecondsLeft((prev) => (prev > 0 ? prev - 1 : 0));
      setResendCooldown((prev) => (prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const handleDigitChange = (idx, val) => {
    const clean = val.replace(/\D/g, '');
    if (!clean) {
      const next = [...digits];
      next[idx] = '';
      setDigits(next);
      return;
    }
    if (clean.length > 1) {
      const pasted = clean.slice(0, 6).split('');
      const next = ['', '', '', '', '', ''];
      pasted.forEach((ch, i) => {
        next[i] = ch;
      });
      setDigits(next);
      const focusIdx = Math.min(5, pasted.length - 1);
      inputRefs.current[focusIdx]?.focus();
      return;
    }
    const next = [...digits];
    next[idx] = clean;
    setDigits(next);
    setErrorMsg('');
    if (idx < 5) {
      inputRefs.current[idx + 1]?.focus();
    }
  };

  const handleKeyDown = (idx, e) => {
    if (e.key === 'Backspace' && !digits[idx] && idx > 0) {
      inputRefs.current[idx - 1]?.focus();
    }
  };

  const handlePaste = (e) => {
    e.preventDefault();
    const pasted = (e.clipboardData.getData('text') || '').replace(/\D/g, '').slice(0, 6);
    if (!pasted) return;
    const next = ['', '', '', '', '', ''];
    pasted.split('').forEach((ch, i) => {
      next[i] = ch;
    });
    setDigits(next);
    inputRefs.current[Math.min(5, pasted.length - 1)]?.focus();
  };

  const handleVerify = async (e) => {
    e.preventDefault();
    const code = digits.join('');
    if (code.length !== 6) {
      setErrorMsg('Please enter all 6 digits of your verification code.');
      return;
    }
    setVerifying(true);
    setErrorMsg('');
    try {
      const res = await authService.verifyOtp({
        email: email || 'citizen@example.in',
        otp_code: code,
        purpose,
        password: state.password,
        full_name: state.fullName,
        phone: state.phone,
        state: state.state,
        preferred_language: state.preferredLanguage,
      });
      setVerified(true);
      if (res.access_token && res.user) {
        completeOtpAuth(res.access_token, res.user);
      }
      toast.success('Email verified securely!');
      setTimeout(() => navigate(state.redirectTo || '/dashboard'), 900);
    } catch (err) {
      setErrorMsg(err?.message || 'Invalid or expired 6-digit code. Please check and try again.');
    } finally {
      setVerifying(false);
    }
  };

  const handleResend = async () => {
    if (resendCooldown > 0 || !email) return;
    try {
      await authService.resendOtp({ email, purpose });
      setResendCooldown(45);
      setSecondsLeft(300);
      setDigits(['', '', '', '', '', '']);
      setErrorMsg('');
      toast.success('A new 6-digit code has been sent to your email.');
      inputRefs.current[0]?.focus();
    } catch (err) {
      setErrorMsg(err?.message || 'Please wait before requesting another code.');
    }
  };

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, '0');
  const secs = String(secondsLeft % 60).padStart(2, '0');

  return (
    <div className="min-h-screen flex flex-col bg-[#F5F9FC] text-[#1E293B]">
      <Navbar />
      <main className="flex-1 flex items-center justify-center px-4 py-12">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          className="w-full max-w-md rounded-3xl border border-[#10243A]/15 bg-white p-8 shadow-lg"
        >
          <div className="flex items-center justify-between">
            <span className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#A9DCC7] text-[#10243A]">
              {verified ? <CheckCircle2 className="h-6 w-6 text-[#245B9B]" /> : <MailCheck className="h-6 w-6" />}
            </span>
            <span className="rounded-full bg-[#F5F9FC] border border-[#A9DCC7]/50 px-3 py-1 text-xs font-semibold text-[#10243A]">
              Expires in {mins}:{secs}
            </span>
          </div>

          <h1 className="mt-5 font-display text-3xl text-[#10243A]">Verify Your Email</h1>
          <p className="mt-2 text-sm text-[#607184]">
            Enter the 6-digit single-use verification code sent to{' '}
            <strong className="text-[#10243A]">{email ? maskEmail(email) : 'your registered email'}</strong>.
          </p>

          <form onSubmit={handleVerify} className="mt-6 space-y-6">
            <div className="grid grid-cols-6 gap-2.5" onPaste={handlePaste}>
              {digits.map((digit, idx) => (
                <input
                  key={idx}
                  ref={(el) => {
                    inputRefs.current[idx] = el;
                  }}
                  type="text"
                  inputMode="numeric"
                  maxLength={1}
                  aria-label={`OTP digit ${idx + 1}`}
                  value={digit}
                  onChange={(e) => handleDigitChange(idx, e.target.value)}
                  onKeyDown={(e) => handleKeyDown(idx, e)}
                  className="h-13 w-full rounded-xl border-2 border-[#10243A]/20 bg-[#F5F9FC] text-center text-xl font-bold text-[#10243A] focus:border-[#10243A] focus:bg-white transition-all"
                />
              ))}
            </div>

            {errorMsg && (
              <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-700" role="alert">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{errorMsg}</span>
              </div>
            )}

            {verified ? (
              <motion.div
                initial={{ scale: 0.95, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                className="flex items-center justify-center gap-2 rounded-full bg-[#245B9B] py-3 text-sm font-semibold text-white"
              >
                <CheckCircle2 className="h-4 w-4" />
                <span>Verified! Entering Citizen Workspace…</span>
              </motion.div>
            ) : (
              <button
                type="submit"
                disabled={verifying}
                className="w-full inline-flex items-center justify-center gap-2 rounded-full bg-[#10243A] py-3 text-sm font-semibold text-[#F5F9FC] hover:bg-[#245B9B] disabled:opacity-60 transition-colors"
              >
                {verifying ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Verifying 6-Digit Code…</span>
                  </>
                ) : (
                  <>
                    <ShieldCheck className="h-4 w-4" />
                    <span>Verify &amp; Continue</span>
                  </>
                )}
              </button>
            )}
          </form>

          <div className="mt-6 flex items-center justify-between border-t border-[#10243A]/10 pt-4 text-xs text-[#607184]">
            <button
              type="button"
              onClick={handleResend}
              disabled={resendCooldown > 0 || !email}
              className="inline-flex items-center gap-1.5 font-semibold text-[#10243A] hover:text-[#245B9B] disabled:opacity-50"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              {resendCooldown > 0 ? `Resend in ${resendCooldown}s` : 'Resend Code'}
            </button>
            <Link to={purpose === 'register' ? '/register' : '/login'} className="hover:underline">
              {purpose === 'register' ? 'Change Email' : 'Back to Sign In'}
            </Link>
          </div>
        </motion.div>
      </main>
    </div>
  );
}
