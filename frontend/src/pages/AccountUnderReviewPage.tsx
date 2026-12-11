import { useEffect, useState, type FormEvent } from 'react'
import { useNavigate, useSearchParams, Link } from 'react-router-dom'
import { CheckCircle2, Clock3, LogOut, RefreshCw, ShieldCheck } from 'lucide-react'
import { getAccountStatus, logoutUser, submitRequestedInformation, type AccountStatus } from '../services/auth'

export default function AccountUnderReviewPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const storedReference = localStorage.getItem('bloodlife_registration_reference') || ''
  const reference = searchParams.get('ref') || storedReference
  const [status, setStatus] = useState<AccountStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [information, setInformation] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [submissionMessage, setSubmissionMessage] = useState('')

  const refreshStatus = async () => {
    if (!reference) {
      setError('Registration reference unavailable. Sign in to continue.')
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    try {
      setStatus(await getAccountStatus(reference))
    } catch {
      setError('The latest status could not be loaded. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refreshStatus()
  }, [reference])

  const approved = status?.account_status === 'APPROVED'
  const rejected = status?.account_status === 'REJECTED'

  useEffect(() => {
    if (approved) {
      navigate(status?.account_type === 'donor' ? '/donor' : '/dashboard', { replace: true })
    }
  }, [approved, navigate, status])

  const handleLogout = async () => {
    await logoutUser()
    navigate('/login', { replace: true })
  }

  const handleSubmitInformation = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setSubmissionMessage('')
    setError('')
    try {
      const response = await submitRequestedInformation(reference, information.trim())
      setSubmissionMessage(response.message)
      setInformation('')
      await refreshStatus()
    } catch {
      setError('Your information could not be submitted. Please refresh the status and try again.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-10 text-slate-900">
      <div className="mx-auto max-w-2xl">
        <Link to="/" className="mb-8 inline-flex items-center gap-2 font-extrabold">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-white">
            <ShieldCheck size={22} />
          </span>
          BloodLife
        </Link>

        <section className="rounded-3xl border border-slate-200 bg-white p-7 shadow-xl shadow-slate-200/60 sm:p-10">
          <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-full bg-amber-50 text-amber-600">
            {approved ? <CheckCircle2 size={34} /> : <Clock3 size={34} />}
          </div>
          <h1 className="mt-5 text-center text-3xl font-extrabold">
            {rejected ? 'Account Application Rejected' : 'Account Under Review'}
          </h1>
          <p className="mx-auto mt-3 max-w-lg text-center text-sm leading-6 text-slate-600">
            {rejected
              ? 'Your application was not approved. Review the reason below and contact the administrator through an organization-approved support channel.'
              : 'Thank you for joining BloodLife. Your registration has been received. Our administration team is reviewing your account. You will be able to access your account after approval.'}
          </p>

          {error && <p role="alert" className="mt-5 rounded-xl bg-red-50 p-3 text-sm text-red-700">{error}</p>}

          <dl className="mt-7 grid gap-3 rounded-2xl bg-slate-50 p-5 text-sm sm:grid-cols-2">
            <div><dt className="text-slate-500">Registration reference</dt><dd className="mt-1 font-bold">{reference || 'Unavailable'}</dd></div>
            <div><dt className="text-slate-500">Approval status</dt><dd className="mt-1 font-bold">{status?.account_status || 'PENDING'}</dd></div>
            <div><dt className="text-slate-500">Account type</dt><dd className="mt-1 font-bold capitalize">{status?.account_type || '—'}</dd></div>
            <div><dt className="text-slate-500">Submission date</dt><dd className="mt-1 font-bold">{status?.submitted_at ? new Date(status.submitted_at).toLocaleString() : '—'}</dd></div>
          </dl>

          {status?.rejection_reason && (
            <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
              <strong>Reason:</strong> {status.rejection_reason}
            </div>
          )}
          {status?.information_request && (
            <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
              <strong>Additional information requested:</strong> {status.information_request}
            </div>
          )}

          {status?.profile_completion_status === 'NEEDS_INFORMATION' && (
            <form onSubmit={(event) => void handleSubmitInformation(event)} className="mt-6 border-t border-slate-200 pt-6">
              <label htmlFor="requested-information" className="block text-sm font-bold text-slate-800">
                Your response
              </label>
              <textarea
                id="requested-information"
                required
                minLength={3}
                maxLength={2000}
                rows={4}
                value={information}
                onChange={(event) => setInformation(event.target.value)}
                className="mt-2 w-full rounded-xl border border-slate-200 p-3 text-sm outline-none focus:border-red-500"
              />
              {submissionMessage && <p role="status" className="mt-2 text-sm text-emerald-700">{submissionMessage}</p>}
              <button
                type="submit"
                disabled={submitting || !information.trim()}
                className="mt-3 rounded-xl bg-red-600 px-5 py-3 text-sm font-bold text-white disabled:opacity-60"
              >
                {submitting ? 'Submitting…' : 'Submit information'}
              </button>
            </form>
          )}

          <div className="mt-6 flex flex-col gap-3 sm:flex-row">
            <button type="button" onClick={() => void refreshStatus()} disabled={loading} className="flex flex-1 items-center justify-center gap-2 rounded-xl bg-red-600 px-5 py-3 text-sm font-bold text-white disabled:opacity-60">
              <RefreshCw size={16} className={loading ? 'animate-spin' : ''} /> Check status
            </button>
            <button type="button" onClick={() => void handleLogout()} className="flex flex-1 items-center justify-center gap-2 rounded-xl border border-slate-200 px-5 py-3 text-sm font-bold text-slate-700">
              <LogOut size={16} /> Logout
            </button>
          </div>
          <p className="mt-5 text-center text-xs text-slate-500">For account review assistance, contact the BloodLife administrator through an organization-approved support channel.</p>
        </section>
      </div>
    </main>
  )
}
