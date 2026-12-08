import { useState } from 'react'
import {
  X,
  UserRound,
  AlertTriangle,
  Trash2,
  Mail,
  CheckCircle2,
} from 'lucide-react'
import {
  type User,
  deleteMyAccount,
  resendVerification,
  devVerifyAccount,
} from '../services/auth'

interface AccountSettingsModalProps {
  user: User
  isOpen: boolean
  onClose: () => void
  onAccountDeleted: () => void
}

export default function AccountSettingsModal({
  user,
  isOpen,
  onClose,
  onAccountDeleted,
}: AccountSettingsModalProps) {
  const [confirmPhrase, setConfirmPhrase] = useState('')
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState('')
  const [isVerified, setIsVerified] = useState(user.is_verified)

  const [resending, setResending] = useState(false)
  const [resendMessage, setResendMessage] = useState('')

  if (!isOpen) return null

  const handleResendVerification = async () => {
    setResending(true)
    setResendMessage('')
    try {
      const res = await resendVerification()
      setResendMessage(res.message || 'Verification link has been sent.')
    } catch (err: unknown) {
      const detail =
        typeof err === 'object' && err !== null && 'response' in err
          ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined
      setResendMessage(
        typeof detail === 'string'
          ? detail
          : 'Failed to send verification email. Please try again.'
      )
    } finally {
      setResending(false)
    }
  }

  const handleDevVerify = async () => {
    try {
      await devVerifyAccount()
      setIsVerified(true)
      setResendMessage('Email successfully verified via development mode.')
    } catch (err: unknown) {
      const detail =
        typeof err === 'object' && err !== null && 'response' in err
          ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined
      setResendMessage(typeof detail === 'string' ? detail : 'Dev verification failed.')
    }
  }

  const handleDelete = async (e: React.FormEvent) => {
    e.preventDefault()
    if (confirmPhrase !== 'DELETE') {
      setDeleteError('You must type DELETE exactly to confirm.')
      return
    }

    setDeleting(true)
    setDeleteError('')

    try {
      await deleteMyAccount(confirmPhrase)
      onAccountDeleted()
    } catch (err: unknown) {
      const detail =
        typeof err === 'object' && err !== null && 'response' in err
          ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined
      setDeleteError(
        typeof detail === 'string'
          ? detail
          : 'Unable to delete account. Please try again.'
      )
      setDeleting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
      <div className="w-full max-w-lg rounded-3xl bg-white p-6 sm:p-8 shadow-2xl max-h-[90vh] overflow-y-auto space-y-6">
        {/* HEADER */}
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-red-50 text-red-600">
              <UserRound size={22} />
            </div>
            <div>
              <h2 className="text-lg font-extrabold text-slate-900">
                Account Settings
              </h2>
              <p className="text-xs text-slate-400">
                Manage your credentials, verification, and privacy
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-xl p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X size={18} />
          </button>
        </div>

        {/* ACCOUNT PROFILE INFO */}
        <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4 text-xs space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-slate-400 font-semibold">Full Name:</span>
            <span className="font-bold text-slate-900">{user.full_name}</span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400 font-semibold">Email Address:</span>
            <span className="font-bold text-slate-900">{user.email}</span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-slate-400 font-semibold">Account Role:</span>
            <span className="font-bold uppercase text-red-600">{user.role}</span>
          </div>

          <div className="flex items-center justify-between border-t border-slate-200/60 pt-3">
            <span className="text-slate-400 font-semibold">Email Verification:</span>
            {isVerified ? (
              <span className="inline-flex items-center gap-1 font-bold text-emerald-700">
                <CheckCircle2 size={13} />
                Verified
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 font-bold text-amber-700">
                <AlertTriangle size={13} />
                Unverified
              </span>
            )}
          </div>

          {!isVerified && (
            <div className="pt-2 space-y-2">
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => void handleResendVerification()}
                  disabled={resending}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs font-semibold text-amber-800 hover:bg-amber-100 disabled:opacity-60"
                >
                  <Mail size={14} />
                  {resending ? 'Sending...' : 'Send Verification Email'}
                </button>

                {import.meta.env.DEV && (
                  <button
                    type="button"
                    onClick={() => void handleDevVerify()}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300 bg-white px-3 py-2 text-xs font-bold text-amber-900 hover:bg-amber-50"
                    title="Development-only instant verification helper"
                  >
                    <CheckCircle2 size={13} className="text-emerald-600" />
                    Dev Quick-Verify
                  </button>
                )}
              </div>

              {resendMessage && (
                <p className="text-[11px] font-medium text-slate-600">
                  {resendMessage}
                </p>
              )}
            </div>
          )}
        </div>

        {/* DANGER ZONE - ACCOUNT DELETION */}
        <div className="rounded-2xl border border-red-200 bg-red-50/40 p-5 space-y-4 text-xs">
          <div className="flex items-center gap-2 text-red-700 font-bold">
            <Trash2 size={17} />
            <h3 className="text-sm">Danger Zone: Delete Account</h3>
          </div>

          <p className="leading-5 text-slate-600">
            Deleting your account will permanently purge your profile, active blood request commitments, unread notifications, and WBC health tracking history. This action is irreversible.
          </p>

          {deleteError && (
            <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-red-700 font-semibold">
              {deleteError}
            </div>
          )}

          <form onSubmit={handleDelete} className="space-y-3">
            <div>
              <label className="block mb-1 font-semibold text-slate-700">
                To confirm, type <span className="font-mono font-bold text-red-600">DELETE</span> below:
              </label>
              <input
                type="text"
                required
                value={confirmPhrase}
                onChange={(e) => setConfirmPhrase(e.target.value)}
                placeholder="DELETE"
                className="w-full rounded-xl border border-red-200 bg-white px-3.5 py-2.5 text-xs font-mono outline-none focus:border-red-500"
              />
            </div>

            <button
              type="submit"
              disabled={confirmPhrase !== 'DELETE' || deleting}
              className="w-full rounded-xl bg-red-600 px-4 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-red-700 disabled:opacity-40"
            >
              {deleting ? 'Erasing Account...' : 'Permanently Delete My Account'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
