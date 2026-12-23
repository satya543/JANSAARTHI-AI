import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate } from 'react-router-dom';
import toast from 'react-hot-toast';
import { UserPlus } from 'lucide-react';
import Navbar from '../components/Navbar';
import FormField from '../components/FormField';
import { useAuth } from '../context/AuthContext';
import { INDIAN_STATES } from '../services/mockData';

const registerSchema = z.object({
  fullName: z.string().min(3, 'Full name must be at least 3 characters'),
  email: z.string().email('Enter a valid email address'),
  phone: z.string().min(10, 'Enter a valid 10-digit mobile number'),
  state: z.string().min(2, 'Select your state'),
  preferredLanguage: z.enum(['en', 'hi', 'te']),
  password: z.string().min(6, 'Password must be at least 6 characters'),
});

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      state: 'Andhra Pradesh',
      preferredLanguage: 'en',
    },
  });

  const onSubmit = async (data) => {
    try {
      await registerUser(data);
      toast.success('Citizen account created!');
      navigate('/dashboard');
    } catch (err) {
      toast.error(err.message || 'Registration failed');
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <Navbar />
      <div className="flex flex-1 items-center justify-center p-4 py-10">
        <div className="w-full max-w-lg rounded-3xl border border-slate-200 bg-white p-8 shadow-sm">
          <div className="flex items-center gap-3 mb-6">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-teal-600 text-white">
              <UserPlus className="h-5 w-5" />
            </div>
            <div>
              <h1 className="text-xl font-extrabold text-navy-800">Citizen Registration</h1>
              <p className="text-xs text-slate-500">Create your unified JANSAARTHI-AI profile</p>
            </div>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <FormField label="Full Name (as per Aadhaar)" error={errors.fullName?.message} required>
              <input
                type="text"
                {...register('fullName')}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
                placeholder="e.g. Ramesh Kumar Reddy"
              />
            </FormField>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField label="Email Address" error={errors.email?.message} required>
                <input
                  type="email"
                  {...register('email')}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
                  placeholder="name@example.in"
                />
              </FormField>
              <FormField label="Mobile Number" error={errors.phone?.message} required>
                <input
                  type="tel"
                  {...register('phone')}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
                  placeholder="+91 98765 43210"
                />
              </FormField>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField label="State / UT" error={errors.state?.message} required>
                <select
                  {...register('state')}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none bg-white"
                >
                  {INDIAN_STATES.map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </FormField>

              <FormField label="Preferred Language" error={errors.preferredLanguage?.message}>
                <select
                  {...register('preferredLanguage')}
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none bg-white"
                >
                  <option value="en">English</option>
                  <option value="hi">हिन्दी (Hindi)</option>
                  <option value="te">తెలుగు (Telugu)</option>
                </select>
              </FormField>
            </div>

            <FormField label="Password" error={errors.password?.message} required>
              <input
                type="password"
                {...register('password')}
                className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-teal-600 focus:outline-none"
                placeholder="Minimum 6 characters"
              />
            </FormField>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-xl bg-navy-800 py-3 text-sm font-bold text-white hover:bg-navy-700 disabled:opacity-60 transition-colors"
            >
              {isSubmitting ? 'Creating Account...' : 'Register Citizen Account'}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-600">
            Already registered?{' '}
            <Link to="/login" className="font-bold text-teal-700 hover:underline">
              Sign in here
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
