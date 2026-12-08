import { useEffect, useState } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import {
  Droplets,
  CheckCircle2,
  AlertTriangle,
  Clock,
  ArrowRight,
  Home,
  ShieldCheck,
} from 'lucide-react'
import { verifyEmail } from '../services/auth'

export default function VerifyEmailPage() {
  const [searchParams] = useSearchParams()
  const token = searchParams.get('token')

  const [loading, setLoading] = useState(() => Boolean(token && token.trim()))
  const [statusType, setStatusType] = useState<
    'success' | 'already_verified' | 'expired' | 'invalid' | null
  >(() => (!token || !token.trim() ? 'invalid' : null))
  const [message, setMessage] = useState(() =>
    !token || !token.trim() ? 'No verification token was provided in the link.' : ''
  )

  useEffect(() => {
    if (!token || !token.trim()) {
      return
    }

    const runVerification = async () => {
      try {
        const res = await verifyEmail(token)
        if (res.message && res.message.toLowerCase().includes('already verified')) {
          setStatusType('already_verified')
          setMessage(res.message)
        } else {
          setStatusType('success')
          setMessage(
            res.message || 'Email address successfully verified! Your BloodLife account is fully confirmed.'
          )
        }
      } catch (err: unknown) {
        const detail =
          typeof err === 'object' && err !== null && 'response' in err
            ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
            : undefined

        const detailStr = typeof detail === 'string' ? detail : ''

        if (detailStr.toLowerCase().includes('expired')) {
          setStatusType('expired')
          setMessage(
            detailStr || 'This verification link has expired. Verification links are valid for 1 hour.'
          )
        } else if (detailStr.toLowerCase().includes('already verified')) {
          setStatusType('already_verified')
          setMessage(detailStr)
        } else {
          setStatusType('invalid')
          setMessage(
            detailStr || 'This verification link is invalid or has already been used.'
          )
        }
      } finally {
        setLoading(false)
      }
    }

    void runVerification()
  }, [token])

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-between text-slate-800">
      {/* HEADER */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-5 py-4">
          <Link to="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-white shadow-sm shadow-red-200">
              <Droplets size={22} />
            </div>
            <div>
              <p className="text-xl font-extrabold text-slate-900">
                Blood<span className="text-red-600">Life</span>
              </p>
              <p className="text-[11px] text-slate-500">
                Email Verification
              </p>
            </div>
          </Link>
        </div>
      </header>

      {/* MAIN CARD */}
      <main className="flex-1 flex items-center justify-center p-4">
        <div className="w-full max-w-md rounded-3xl border border-slate-100 bg-white p-8 text-center shadow-lg sm:p-10">
          {loading ? (
            <div className="space-y-4">
              <div className="mx-auto h-12 w-12 animate-spin rounded-full border-4 border-red-100 border-t-red-600" />
              <h2 className="text-lg font-bold text-slate-900">
                Verifying Email Address...
              </h2>
              <p className="text-xs text-slate-500">
                Validating your confirmation token with the BloodLife registry
              </p>
            </div>
          ) : statusType === 'success' ? (
            <div>
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600">
                <CheckCircle2 size={36} />
              </div>

              <h2 className="mt-5 text-xl font-extrabold text-slate-900">
                Email Verified!
              </h2>

              <p className="mt-2 text-xs leading-6 text-slate-500">
                {message}
              </p>

              <div className="mt-8 flex flex-col gap-3">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-red-600 px-5 py-3 text-xs font-bold text-white shadow-sm hover:bg-red-700"
                >
                  <Home size={15} />
                  Proceed to Dashboard
                </Link>

                <Link
                  to="/login"
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 px-5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Sign In to Account
                </Link>
              </div>
            </div>
          ) : statusType === 'already_verified' ? (
            <div>
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
                <ShieldCheck size={36} />
              </div>

              <h2 className="mt-5 text-xl font-extrabold text-slate-900">
                Already Verified
              </h2>

              <p className="mt-2 text-xs leading-6 text-slate-500">
                {message || 'Your BloodLife account email address is already verified.'}
              </p>

              <div className="mt-8">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-red-600 px-6 py-3 text-xs font-bold text-white shadow-sm hover:bg-red-700"
                >
                  <Home size={15} />
                  Go to Dashboard
                </Link>
              </div>
            </div>
          ) : statusType === 'expired' ? (
            <div>
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-amber-50 text-amber-600">
                <Clock size={36} />
              </div>

              <h2 className="mt-5 text-xl font-extrabold text-slate-900">
                Verification Link Expired
              </h2>

              <p className="mt-2 text-xs leading-6 text-slate-500">
                {message ||
                  'This verification link has expired. Verification links are valid for 1 hour for your security.'}
              </p>

              <div className="mt-8 flex flex-col gap-3">
                <Link
                  to="/dashboard"
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-red-600 px-5 py-3 text-xs font-bold text-white shadow-sm hover:bg-red-700"
                >
                  Sign In to Request New Link
                  <ArrowRight size={15} />
                </Link>
              </div>
            </div>
          ) : (
            <div>
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-red-50 text-red-600">
                <AlertTriangle size={36} />
              </div>

              <h2 className="mt-5 text-xl font-extrabold text-slate-900">
                Invalid Verification Link
              </h2>

              <p className="mt-2 text-xs leading-6 text-slate-500">
                {message ||
                  'This verification link is invalid or has already been used. Please log in to check your account status.'}
              </p>

              <div className="mt-8">
                <Link
                  to="/login"
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-6 py-3 text-xs font-bold text-white shadow-sm hover:bg-slate-800"
                >
                  <ArrowRight size={15} />
                  Return to Sign In
                </Link>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* FOOTER */}
      <footer className="border-t border-slate-200 bg-white py-5 text-center text-xs text-slate-400">
        © 2026 BloodLife Humanitarian Platform · Every Drop Counts
      </footer>
    </div>
  )
}
