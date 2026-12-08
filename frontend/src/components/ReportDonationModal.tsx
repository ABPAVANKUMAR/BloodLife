import { useState } from 'react'
import {
  X,
  HeartHandshake,
  Calendar,
  Building,
  MapPin,
  FileCheck,
  AlertCircle,
} from 'lucide-react'
import {
  reportDonation,
  type DonationParticipation,
  type DonationReportInput,
} from '../services/lifecycle'

interface ReportDonationModalProps {
  participation: DonationParticipation
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
}

export default function ReportDonationModal({
  participation,
  isOpen,
  onClose,
  onSuccess,
}: ReportDonationModalProps) {
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const todayStr = new Date().toISOString().split('T')[0]

  const [formData, setFormData] = useState<DonationReportInput>({
    donation_date: todayStr,
    hospital_name: participation.request?.hospital_name || participation.hospital_name || '',
    hospital_location: participation.request
      ? `${participation.request.locality ? `${participation.request.locality}, ` : ''}${participation.request.city}`
      : participation.hospital_location || '',
    units_donated: 1,
    proof_reference: '',
    donor_notes: '',
  })

  if (!isOpen) return null

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)

    if (formData.donation_date > todayStr) {
      setError('Donation date cannot be in the future.')
      setSubmitting(false)
      return
    }

    try {
      await reportDonation(participation.id, {
        ...formData,
        hospital_name: formData.hospital_name.trim(),
        hospital_location: formData.hospital_location.trim(),
        proof_reference: formData.proof_reference?.trim() || null,
        donor_notes: formData.donor_notes?.trim() || null,
      })

      onSuccess()
      onClose()
    } catch (err: unknown) {
      const message =
        typeof err === 'object' && err !== null && 'response' in err
          ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined
      setError(
        typeof message === 'string'
          ? message
          : 'Failed to submit donation report. Please check details and try again.'
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-3xl bg-white p-6 shadow-2xl sm:p-7">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-red-50 text-red-600">
              <HeartHandshake size={24} />
            </div>
            <div>
              <h3 className="text-lg font-bold text-slate-900">
                Report Completed Blood Donation
              </h3>
              <p className="text-xs text-slate-500">
                Request #{participation.request_id} · {participation.request?.blood_group || 'Blood'} Donation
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

        {error && (
          <div className="mt-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">
            <AlertCircle size={16} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 space-y-4 text-xs">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                Donation Date *
              </label>
              <div className="relative">
                <Calendar className="absolute left-3 top-2.5 text-slate-400" size={15} />
                <input
                  type="date"
                  required
                  max={todayStr}
                  value={formData.donation_date}
                  onChange={(e) => setFormData({ ...formData, donation_date: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 outline-none focus:border-red-500"
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block font-semibold text-slate-700">
                Units Donated *
              </label>
              <input
                type="number"
                required
                min="1"
                max="10"
                value={formData.units_donated}
                onChange={(e) => setFormData({ ...formData, units_donated: Number(e.target.value) })}
                className="w-full rounded-xl border border-slate-200 px-3 py-2.5 outline-none focus:border-red-500"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-semibold text-slate-700">
              Hospital / Blood Center Name *
            </label>
            <div className="relative">
              <Building className="absolute left-3 top-2.5 text-slate-400" size={15} />
              <input
                type="text"
                required
                value={formData.hospital_name}
                onChange={(e) => setFormData({ ...formData, hospital_name: e.target.value })}
                placeholder="e.g. Victoria Hospital Blood Center"
                className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 outline-none focus:border-red-500"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-semibold text-slate-700">
              Hospital Location / City *
            </label>
            <div className="relative">
              <MapPin className="absolute left-3 top-2.5 text-slate-400" size={15} />
              <input
                type="text"
                required
                value={formData.hospital_location}
                onChange={(e) => setFormData({ ...formData, hospital_location: e.target.value })}
                placeholder="e.g. Chamrajpet, Bengaluru"
                className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 outline-none focus:border-red-500"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-semibold text-slate-700">
              Donation Slip / Token / Reference ID (Optional)
            </label>
            <div className="relative">
              <FileCheck className="absolute left-3 top-2.5 text-slate-400" size={15} />
              <input
                type="text"
                value={formData.proof_reference || ''}
                onChange={(e) => setFormData({ ...formData, proof_reference: e.target.value })}
                placeholder="e.g. DON-2026-9812 or Hospital blood unit tag"
                className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 outline-none focus:border-red-500"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-semibold text-slate-700">
              Additional Notes (Optional)
            </label>
            <textarea
              rows={2}
              value={formData.donor_notes || ''}
              onChange={(e) => setFormData({ ...formData, donor_notes: e.target.value })}
              placeholder="Any details to help the requester verify your donation..."
              className="w-full rounded-xl border border-slate-200 p-2.5 outline-none focus:border-red-500"
            />
          </div>

          <p className="rounded-xl bg-slate-50 p-3 leading-5 text-slate-500">
            Submitting this report will notify the blood requester for review. Once verified, the donation will be permanently logged in your history and your official Recognition E-Certificate will be generated.
          </p>

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={submitting}
              className="rounded-xl border border-slate-200 px-4 py-2 font-semibold text-slate-600 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-red-600 px-5 py-2 font-bold text-white shadow-sm hover:bg-red-700 disabled:opacity-60"
            >
              {submitting ? 'Submitting...' : 'Submit for Verification'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
