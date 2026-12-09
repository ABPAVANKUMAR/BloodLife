import { useState, useEffect } from 'react'
import {
  Award,
  Download,
  CheckCircle2,
  FileText,
  ShieldCheck,
  RefreshCw,
} from 'lucide-react'
import {
  getMyDonationHistory,
  downloadCertificatePdf,
  getDonorDeferralStatus,
  type DonationRecord,
  type DeferralStatus,
} from '../services/lifecycle'

export default function DonationHistory() {
  const [history, setHistory] = useState<DonationRecord[]>([])
  const [deferral, setDeferral] = useState<DeferralStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [downloadingId, setDownloadingId] = useState<number | null>(null)

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      const [histData, defData] = await Promise.all([
        getMyDonationHistory(),
        getDonorDeferralStatus(),
      ])
      setHistory(histData)
      setDeferral(defData)
    } catch (err) {
      console.error('Failed to load donation history:', err)
      setError('Unable to load your donation history. Please check connection.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadData()
  }, [])

  const handleDownload = async (record: DonationRecord) => {
    if (!record.certificate_id || !record.certificate_number) return
    setDownloadingId(record.id)
    try {
      await downloadCertificatePdf(record.certificate_id, record.certificate_number)
    } catch (err) {
      console.error('Download failed:', err)
      alert('Could not download certificate. Please try again.')
    } finally {
      setDownloadingId(null)
    }
  }

  const totalUnits = history.reduce((acc, curr) => acc + (curr.units_donated || 1), 0)

  return (
    <section id="donation-history" className="scroll-mt-24 mt-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <div className="rounded-xl bg-amber-50 p-2 text-amber-600">
              <Award size={24} />
            </div>
            <h2 className="text-2xl font-bold text-slate-900">
              My Donation History & E-Certificates
            </h2>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Permanent record of your verified voluntary blood contributions and recognition certificates.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadData()}
          className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 shadow-sm"
        >
          <RefreshCw size={14} />
          Refresh History
        </button>
      </div>

      {/* Deferral / Clinical Eligibility Status Banner */}
      <div id="eligibility" className="scroll-mt-24" />
      {deferral && (
        <div
          className={`mt-5 rounded-2xl p-4 text-xs leading-5 border ${
            deferral.is_currently_eligible
              ? 'border-emerald-200 bg-emerald-50/70 text-emerald-900'
              : 'border-blue-200 bg-blue-50/70 text-blue-900'
          }`}
        >
          <div className="flex items-start gap-2.5">
            <ShieldCheck
              className={`mt-0.5 shrink-0 ${
                deferral.is_currently_eligible ? 'text-emerald-600' : 'text-blue-600'
              }`}
              size={18}
            />
            <div>
              <span className="font-bold">
                {deferral.is_currently_eligible
                  ? 'Clinical Eligibility: Eligible to Donate'
                  : 'Post-Donation Clinical Recovery Window'}
              </span>
              <p className="mt-0.5">
                {deferral.is_currently_eligible
                  ? `You have satisfied the standard ${deferral.deferral_days}-day deferral window. Thank you for maintaining availability!`
                  : `In accordance with medical guidelines (${deferral.deferral_days}-day deferral policy), your next eligibility review date is ${
                      deferral.next_eligible_date
                        ? new Date(deferral.next_eligible_date).toLocaleDateString()
                        : 'pending'
                    } (${deferral.days_remaining} day(s) remaining).`}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Summary Metrics */}
      <div className="mt-5 grid grid-cols-2 gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
          <span className="text-xs text-slate-500 font-semibold uppercase tracking-wider">
            Verified Donations
          </span>
          <p className="mt-1 text-3xl font-extrabold text-slate-900">
            {history.length}
          </p>
          <p className="text-[11px] text-slate-400">Total verified events</p>
        </div>

        <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
          <span className="text-xs text-slate-500 font-semibold uppercase tracking-wider">
            Total Units Given
          </span>
          <p className="mt-1 text-3xl font-extrabold text-red-600">
            {totalUnits}
          </p>
          <p className="text-[11px] text-slate-400">Blood units donated</p>
        </div>

        <div id="certificates" className="scroll-mt-24 col-span-2 sm:col-span-1 rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
          <span className="text-xs text-slate-500 font-semibold uppercase tracking-wider">
            Recognition E-Certificates
          </span>
          <p className="mt-1 text-3xl font-extrabold text-amber-600">
            {history.filter((r) => r.certificate_id).length}
          </p>
          <p className="text-[11px] text-slate-400">Available to download</p>
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700">
          {error}
        </div>
      )}

      {/* Records Table */}
      <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200">
        <div className="bg-slate-50 px-5 py-3 border-b border-slate-200">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700">
            Donation Records Log
          </h4>
        </div>

        {loading ? (
          <div className="p-8 text-center text-xs text-slate-400">
            Loading donation records...
          </div>
        ) : history.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-100 bg-white text-slate-500 font-semibold">
                <tr>
                  <th className="px-4 py-3">Donation Date</th>
                  <th className="px-4 py-3">Blood Group</th>
                  <th className="px-4 py-3">Units</th>
                  <th className="px-4 py-3">Hospital & Location</th>
                  <th className="px-4 py-3">Record ID</th>
                  <th className="px-4 py-3">Verification</th>
                  <th className="px-4 py-3 text-right">E-Certificate</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {history.map((record) => (
                  <tr key={record.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-semibold text-slate-800">
                      {record.donation_date}
                    </td>

                    <td className="px-4 py-3">
                      <span className="inline-block rounded bg-red-50 px-2 py-0.5 font-bold text-red-700">
                        {record.blood_group}
                      </span>
                    </td>

                    <td className="px-4 py-3 font-medium text-slate-700">
                      {record.units_donated} unit(s)
                    </td>

                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-800">
                        {record.hospital_name}
                      </div>
                      <div className="text-[11px] text-slate-400">
                        {record.hospital_location}
                      </div>
                    </td>

                    <td className="px-4 py-3 text-slate-500 font-mono text-[11px]">
                      #{record.id}
                    </td>

                    <td className="px-4 py-3">
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700">
                        <CheckCircle2 size={13} />
                        Verified
                      </span>
                      <p className="mt-0.5 text-[10px] text-slate-400">
                        by {record.verifier_name}
                      </p>
                    </td>

                    <td className="px-4 py-3 text-right">
                      {record.certificate_id ? (
                        <button
                          type="button"
                          onClick={() => void handleDownload(record)}
                          disabled={downloadingId === record.id}
                          className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-3 py-1.5 text-xs font-bold text-white shadow-sm hover:bg-amber-600 disabled:opacity-60"
                        >
                          <Download size={13} />
                          {downloadingId === record.id ? 'Downloading...' : 'PDF Certificate'}
                        </button>
                      ) : (
                        <span className="text-[11px] text-slate-400">Processing</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-8 text-center text-slate-500">
            <FileText className="mx-auto text-slate-300" size={34} />
            <p className="mt-3 text-sm font-semibold text-slate-700">
              No donation records yet
            </p>
            <p className="mt-1 text-xs text-slate-400 max-w-sm mx-auto">
              When you accept a blood request and your donation is verified by the requester, your permanent donation log and recognition e-certificates will appear here.
            </p>
          </div>
        )}
      </div>
    </section>
  )
}
