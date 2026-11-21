
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import {
  HeartPulse,
  Mail,
  Lock,
  User,
  Eye,
  EyeOff,
  ArrowRight,
  Droplet,
  ShieldCheck,
} from 'lucide-react'
import { loginUser, registerUser } from '../services/auth'

type AuthMode = 'login' | 'register'
type UserRole = 'donor' | 'requester'

function AuthPage() {
  const navigate = useNavigate()

  const [mode, setMode] = useState<AuthMode>('login')
  const [role, setRole] = useState<UserRole>('requester')
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    setError('')
    setSuccess('')

    if (password.length < 8) {
      setError('Password must contain at least 8 characters.')
      return
    }

    setLoading(true)

    try {
      if (mode === 'register') {
        await registerUser({
          full_name: fullName.trim(),
          email: email.trim(),
          password,
          role,
        })

        setSuccess('Account created successfully! Please log in.')
        setMode('login')
        setPassword('')
      } else {
        const result = await loginUser({
          email: email.trim(),
          password,
        })

        navigate(result.user.role === 'donor' ? '/donor' : '/dashboard')
      }
    } catch (err: unknown) {
      const message =
        typeof err === 'object' &&
        err !== null &&
        'response' in err
          ? (err as { response?: { data?: { detail?: string } } })
              .response?.data?.detail
          : undefined

      setError(
        typeof message === 'string'
          ? message
          : 'Unable to connect. Please check your details and try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-red-50/60 px-4 py-8">
      <div className="mx-auto max-w-6xl">
        <Link to="/" className="mb-8 inline-flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-red-600 text-white">
            <HeartPulse size={27} />
          </div>
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900">
              Blood<span className="text-red-600">Life</span>
            </h1>
            <p className="text-xs font-semibold tracking-widest text-slate-500">
              EVERY DROP MATTERS
            </p>
          </div>
        </Link>

        <div className="grid overflow-hidden rounded-3xl bg-white shadow-xl shadow-red-100 lg:grid-cols-2">
          <div className="hidden flex-col justify-between bg-red-600 p-12 text-white lg:flex">
            <div>
              <span className="inline-flex items-center gap-2 rounded-full bg-white/15 px-4 py-2 text-sm font-semibold">
                <Droplet size={17} />
                Community-powered platform
              </span>

              <h2 className="mt-10 text-5xl font-extrabold leading-tight">
                Give Blood.
                <br />
                Share Life.
              </h2>

              <p className="mt-6 max-w-md leading-8 text-red-100">
                Join a community that connects voluntary blood donors with
                people in need. Every contribution can make a difference.
              </p>
            </div>

            <div className="rounded-2xl bg-white/10 p-6">
              <ShieldCheck size={30} />
              <h3 className="mt-4 text-lg font-bold">Your trust matters</h3>
              <p className="mt-2 text-sm leading-6 text-red-100">
                BloodLife is designed around donor consent, privacy and
                responsible coordination.
              </p>
            </div>
          </div>

          <div className="p-6 sm:p-10 lg:p-12">
            <p className="text-sm font-bold uppercase tracking-widest text-red-600">
              Welcome to BloodLife
            </p>

            <h2 className="mt-3 text-3xl font-extrabold text-slate-900">
              {mode === 'login' ? 'Welcome back!' : 'Create your account'}
            </h2>

            <p className="mt-3 text-slate-500">
              {mode === 'login'
                ? 'Log in to continue to your BloodLife account.'
                : 'Join the community and make a difference.'}
            </p>

            <div className="mt-8 grid grid-cols-2 rounded-xl bg-slate-100 p-1">
              <button
                type="button"
                onClick={() => {
                  setMode('login')
                  setError('')
                  setSuccess('')
                }}
                className={`rounded-lg py-3 text-sm font-bold ${
                  mode === 'login'
                    ? 'bg-white text-red-600 shadow-sm'
                    : 'text-slate-500'
                }`}
              >
                Log In
              </button>

              <button
                type="button"
                onClick={() => {
                  setMode('register')
                  setError('')
                  setSuccess('')
                }}
                className={`rounded-lg py-3 text-sm font-bold ${
                  mode === 'register'
                    ? 'bg-white text-red-600 shadow-sm'
                    : 'text-slate-500'
                }`}
              >
                Register
              </button>
            </div>

            {error && (
              <div role="alert" className="mt-5 rounded-xl bg-red-50 p-4 text-sm text-red-700">
                {error}
              </div>
            )}

            {success && (
              <div role="status" className="mt-5 rounded-xl bg-green-50 p-4 text-sm text-green-700">
                {success}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-7 space-y-5">
              {mode === 'register' && (
                <>
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Full Name
                    </label>
                    <div className="relative">
                      <User className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={19} />
                      <input
                        type="text"
                        required
                        minLength={2}
                        maxLength={120}
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Enter your full name"
                        className="w-full rounded-xl border border-slate-200 py-3.5 pl-12 pr-4 outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Register As
                    </label>
                    <div className="grid grid-cols-2 gap-3">
                      {(['donor', 'requester'] as UserRole[]).map((item) => (
                        <button
                          key={item}
                          type="button"
                          onClick={() => setRole(item)}
                          className={`rounded-xl border p-3 font-semibold capitalize ${
                            role === item
                              ? 'border-red-500 bg-red-50 text-red-600'
                              : 'border-slate-200 text-slate-600'
                          }`}
                        >
                          {item}
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Email Address
                </label>
                <div className="relative">
                  <Mail className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={19} />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="w-full rounded-xl border border-slate-200 py-3.5 pl-12 pr-4 outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  />
                </div>
              </div>

              <div>
                <label className="mb-2 block text-sm font-semibold text-slate-700">
                  Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400" size={19} />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    required
                    minLength={8}
                    maxLength={128}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="At least 8 characters"
                    className="w-full rounded-xl border border-slate-200 py-3.5 pl-12 pr-12 outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400"
                  >
                    {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-red-600 py-4 font-bold text-white shadow-lg shadow-red-200 transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading
                  ? 'Please wait...'
                  : mode === 'login'
                    ? 'Log In'
                    : 'Create Account'}
                {!loading && <ArrowRight size={18} />}
              </button>
            </form>

            <p className="mt-7 text-center text-xs leading-6 text-slate-400">
              By continuing, you agree to use BloodLife responsibly.
              BloodLife is a coordination platform, not a substitute for
              professional medical or blood-bank advice.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default AuthPage
