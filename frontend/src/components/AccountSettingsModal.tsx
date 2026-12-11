import { useEffect, useState } from 'react'
import {
  X,
  UserRound,
  Trash2,
} from 'lucide-react'
import api from '../services/api'
import {
  type User,
  deleteMyAccount,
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
  const [preferences, setPreferences] = useState({
    notification_account_updates: true,
    notification_request_updates: true,
    notification_match_updates: true,
  })
  const [preferenceMessage, setPreferenceMessage] = useState('')

  useEffect(() => {
    if (!isOpen) return
    void api.get('/api/notifications/preferences').then((response) => {
      setPreferences(response.data)
    }).catch(() => {
      setPreferenceMessage('Notification preferences could not be loaded.')
    })
  }, [isOpen])

  const savePreferences = async () => {
    setPreferenceMessage('')
    try {
      const response = await api.patch('/api/notifications/preferences', preferences)
      setPreferences(response.data)
      setPreferenceMessage('Notification preferences saved.')
    } catch {
      setPreferenceMessage('Notification preferences could not be saved.')
    }
  }

  if (!isOpen) return null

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
            <span className="text-slate-400 font-semibold">Account Approval:</span>
            <span className="font-bold text-slate-900">
              {user.account_approval_status || 'PENDING'}
            </span>
          </div>

        </div>

        <div className="rounded-2xl border border-slate-200 p-5 space-y-3 text-xs">
          <h3 className="text-sm font-bold text-slate-900">Notification Preferences</h3>
          {([
            ['notification_account_updates', 'Account approval and review updates'],
            ['notification_request_updates', 'Request status changes'],
            ['notification_match_updates', 'Compatible blood request alerts'],
          ] as const).map(([field, label]) => (
            <label key={field} className="flex items-center justify-between gap-3 rounded-lg border border-slate-100 px-3 py-2">
              <span className="text-slate-700">{label}</span>
              <input
                type="checkbox"
                checked={preferences[field]}
                onChange={(event) => setPreferences((current) => ({ ...current, [field]: event.target.checked }))}
                className="h-4 w-4 accent-red-600"
              />
            </label>
          ))}
          {preferenceMessage && <p role="status" className="text-slate-600">{preferenceMessage}</p>}
          <button type="button" onClick={() => void savePreferences()} className="rounded-xl border border-slate-300 px-4 py-2 font-bold text-slate-700 hover:bg-slate-50">
            Save Notification Preferences
          </button>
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
