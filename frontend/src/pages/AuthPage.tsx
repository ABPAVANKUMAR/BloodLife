import { useState } from 'react'
import { useNavigate, useSearchParams, Link } from 'react-router-dom'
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
  KeyRound,
  RotateCcw,
} from 'lucide-react'
import {
  loginUser,
  registerUser,
  forgotPassword,
  resetPassword,
} from '../services/auth'

type AuthMode = 'login' | 'register' | 'forgot_password'
type UserRole = 'donor' | 'requester'

function AuthPage() {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const initialMode: AuthMode = searchParams.get('mode') === 'register' ? 'register' : 'login'
  const initialRole: UserRole = searchParams.get('role') === 'donor' ? 'donor' : 'requester'

  const [mode, setMode] = useState<AuthMode>(initialMode)
  const [role, setRole] = useState<UserRole>(initialRole)
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [termsAccepted, setTermsAccepted] = useState(false)
  const [showPassword, setShowPassword] = useState(false)

  // Forgot password states
  const [resetToken, setResetToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [resetStep, setResetStep] = useState<'request' | 'submit'>('request')

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const validateEmail = (val: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val)

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    setError('')
    setSuccess('')

    if (!validateEmail(email.trim())) {
      setError('Please enter a valid email address.')
      return
    }

    if (mode !== 'forgot_password' && password.length < 8) {
      setError('Password must contain at least 8 characters.')
      return
    }

    if (mode === 'register' && !termsAccepted) {
      setError('You must accept the Terms and Conditions and Privacy Policy to register.')
      return
    }

    setLoading(true)

    try {
      if (mode === 'register') {
        const registration = await registerUser({
          full_name: fullName.trim(),
          email: email.trim(),
          password,
          role,
          terms_accepted: termsAccepted,
          terms_version: '1.0',
        })

        setSuccess(`${registration.verification_message} Email mailbox ownership is not claimed by this approval status.`)
        setMode('login')
        setPassword('')
      } else if (mode === 'login') {
        const result = await loginUser({
          email: email.trim(),
          password,
        })

        navigate(
          result.user.role === 'admin'
            ? '/admin'
            : result.user.role === 'donor'
              ? '/donor'
              : '/dashboard'
        )
      } else if (mode === 'forgot_password') {
        if (resetStep === 'request') {
          const res = await forgotPassword(email.trim())
          setSuccess(res.message || 'Reset instructions have been generated. Enter token below.')
          setResetStep('submit')
        } else {
          if (newPassword.length < 8) {
            setError('New password must contain at least 8 characters.')
            setLoading(false)
            return
          }
          const res = await resetPassword(resetToken.trim(), newPassword)
          setSuccess(res.message || 'Password successfully reset! You can now log in.')
          setMode('login')
          setResetStep('request')
          setResetToken('')
          setNewPassword('')
        }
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
          : 'Unable to connect to BloodLife. Please check your credentials and try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-red-50/60 px-4 py-8 flex flex-col justify-between">
      <div className="mx-auto max-w-6xl w-full">
        <Link to="/" className="mb-8 inline-flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-red-600 text-white shadow-sm shadow-red-200">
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
          {/* LEFT BANNER */}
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
                Join an active humanitarian network connecting voluntary blood donors with
                patients facing urgent medical emergencies.
              </p>
            </div>

            <div className="rounded-2xl bg-white/10 p-6 space-y-2">
              <ShieldCheck size={30} />
              <h3 className="text-lg font-bold">Your Privacy is Protected</h3>
              <p className="text-xs leading-5 text-red-100">
                Personal phone numbers and residential coordinates are never publicly exposed. BloodLife ensures responsible, consent-based coordination.
              </p>
            </div>
          </div>

          {/* RIGHT AUTH CARD */}
          <div className="p-6 sm:p-10 lg:p-12">
            <p className="text-xs font-bold uppercase tracking-widest text-red-600">
              BloodLife Authentication
            </p>

            <h2 className="mt-2 text-3xl font-extrabold text-slate-900">
              {mode === 'login'
                ? 'Welcome back!'
                : mode === 'register'
                  ? 'Create your account'
                  : 'Reset your password'}
            </h2>

            <p className="mt-2 text-xs text-slate-500">
              {mode === 'login'
                ? 'Sign in to access your donor history or emergency blood requests.'
                : mode === 'register'
                  ? 'Join as a donor or emergency requester to save lives.'
                  : 'Enter your registered email to receive password reset instructions.'}
            </p>

            {/* MODE SWITCHER */}
            {mode !== 'forgot_password' ? (
              <div className="mt-7 grid grid-cols-2 rounded-xl bg-slate-100 p-1">
                <button
                  type="button"
                  onClick={() => {
                    setMode('login')
                    setError('')
                    setSuccess('')
                  }}
                  className={`rounded-lg py-2.5 text-xs font-bold transition ${
                    mode === 'login'
                      ? 'bg-white text-red-600 shadow-xs'
                      : 'text-slate-500 hover:text-slate-800'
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
                  className={`rounded-lg py-2.5 text-xs font-bold transition ${
                    mode === 'register'
                      ? 'bg-white text-red-600 shadow-xs'
                      : 'text-slate-500 hover:text-slate-800'
                  }`}
                >
                  Register
                </button>
              </div>
            ) : (
              <div className="mt-6">
                <button
                  type="button"
                  onClick={() => {
                    setMode('login')
                    setError('')
                    setSuccess('')
                  }}
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-red-600 hover:text-red-700"
                >
                  <RotateCcw size={13} />
                  Return to Sign In
                </button>
              </div>
            )}

            {/* ALERTS */}
            {error && (
              <div role="alert" className="mt-5 rounded-xl border border-red-200 bg-red-50 p-3.5 text-xs text-red-700">
                {error}
              </div>
            )}

            {success && (
              <div role="status" className="mt-5 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-xs text-emerald-800">
                {success}
              </div>
            )}

            {/* MAIN FORM */}
            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              {mode === 'register' && (
                <>
                  <div>
                    <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                      Full Name *
                    </label>
                    <div className="relative">
                      <User className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={17} />
                      <input
                        type="text"
                        required
                        minLength={2}
                        maxLength={120}
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="e.g. John Doe"
                        className="w-full rounded-xl border border-slate-200 py-3 pl-10 pr-4 text-xs outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                      Register As *
                    </label>
                    <div className="grid grid-cols-2 gap-3">
                      {(['donor', 'requester'] as UserRole[]).map((item) => (
                        <button
                          key={item}
                          type="button"
                          onClick={() => setRole(item)}
                          className={`rounded-xl border p-2.5 text-xs font-bold capitalize transition ${
                            role === item
                              ? 'border-red-500 bg-red-50 text-red-600 shadow-2xs'
                              : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                          }`}
                        >
                          {item === 'donor' ? 'Voluntary Donor' : 'Blood Requester'}
                        </button>
                      ))}
                    </div>
                  </div>
                </>
              )}

              {/* EMAIL FIELD */}
              {mode !== 'forgot_password' || resetStep === 'request' ? (
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                    Email Address *
                  </label>
                  <div className="relative">
                    <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={17} />
                    <input
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="you@example.com"
                      className="w-full rounded-xl border border-slate-200 py-3 pl-10 pr-4 text-xs outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
                    />
                  </div>
                </div>
              ) : null}

              {/* PASSWORD FIELD (FOR LOGIN & REGISTER) */}
              {mode !== 'forgot_password' && (
                <div>
                  <div className="mb-1.5 flex items-center justify-between">
                    <label className="text-xs font-semibold text-slate-700">
                      Password *
                    </label>
                    {mode === 'login' && (
                      <button
                        type="button"
                        onClick={() => {
                          setMode('forgot_password')
                          setError('')
                          setSuccess('')
                          setResetStep('request')
                        }}
                        className="text-[11px] font-semibold text-red-600 hover:text-red-700"
                      >
                        Forgot Password?
                      </button>
                    )}
                  </div>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={17} />
                    <input
                      type={showPassword ? 'text' : 'password'}
                      required
                      minLength={8}
                      maxLength={128}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="At least 8 characters"
                      className="w-full rounded-xl border border-slate-200 py-3 pl-10 pr-11 text-xs outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      aria-label={showPassword ? 'Hide password' : 'Show password'}
                      className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    >
                      {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                    </button>
                  </div>
                </div>
              )}

              {/* FORGOT PASSWORD: STEP 2 (TOKEN & NEW PASSWORD) */}
              {mode === 'forgot_password' && resetStep === 'submit' && (
                <>
                  <div>
                    <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                      Reset Security Token *
                    </label>
                    <div className="relative">
                      <KeyRound className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={17} />
                      <input
                        type="text"
                        required
                        value={resetToken}
                        onChange={(e) => setResetToken(e.target.value)}
                        placeholder="Paste verification token"
                        className="w-full rounded-xl border border-slate-200 py-3 pl-10 pr-4 text-xs font-mono outline-none focus:border-red-500"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                      New Password *
                    </label>
                    <div className="relative">
                      <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" size={17} />
                      <input
                        type="password"
                        required
                        minLength={8}
                        value={newPassword}
                        onChange={(e) => setNewPassword(e.target.value)}
                        placeholder="Minimum 8 characters"
                        className="w-full rounded-xl border border-slate-200 py-3 pl-10 pr-4 text-xs outline-none focus:border-red-500"
                      />
                    </div>
                  </div>
                </>
              )}

              {mode === 'register' && (
                <label className="flex items-start gap-3 rounded-xl border border-slate-200 p-3 text-xs text-slate-600">
                  <input
                    type="checkbox"
                    required
                    checked={termsAccepted}
                    onChange={(event) => setTermsAccepted(event.target.checked)}
                    className="mt-0.5 h-4 w-4 accent-red-600"
                  />
                  <span>
                    I accept the{' '}
                    <Link to="/terms" target="_blank" className="font-bold text-red-600 underline">
                      Terms and Conditions
                    </Link>{' '}
                    and{' '}
                    <Link to="/privacy" target="_blank" className="font-bold text-red-600 underline">
                      Privacy Policy
                    </Link>.
                  </span>
                </label>
              )}

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-red-600 py-3.5 text-xs font-bold text-white shadow-md shadow-red-200 transition hover:bg-red-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading ? (
                  <span>Please wait...</span>
                ) : mode === 'login' ? (
                  <>
                    <span>Sign In to BloodLife</span>
                    <ArrowRight size={15} />
                  </>
                ) : mode === 'register' ? (
                  <>
                    <span>Create Free Account</span>
                    <ArrowRight size={15} />
                  </>
                ) : resetStep === 'request' ? (
                  <span>Generate Reset Instructions</span>
                ) : (
                  <span>Update Password</span>
                )}
              </button>
            </form>

            <div className="mt-8 border-t border-slate-100 pt-5 text-center text-[11px] text-slate-400 space-y-1">
              <p>
                By using BloodLife, you agree to our{' '}
                <Link to="/terms" className="text-slate-600 underline hover:text-red-600">
                  Terms of Service
                </Link>{' '}
                and{' '}
                <Link to="/privacy" className="text-slate-600 underline hover:text-red-600">
                  Privacy Policy
                </Link>.
              </p>
              <p>Voluntary, altruistic donation. No commercial sale of blood.</p>
            </div>
          </div>
        </div>
      </div>

      <footer className="mt-8 text-center text-xs text-slate-400">
        © {new Date().getFullYear()} BloodLife Humanitarian Platform · Every Drop Counts
      </footer>
    </div>
  )
}

export default AuthPage
