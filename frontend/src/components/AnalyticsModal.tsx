import { useEffect, useState } from 'react'
import {
  X,
  Activity,
  Droplets,
  MapPin,
  RefreshCw,
  TrendingUp,
} from 'lucide-react'
import { getPlatformAnalytics, type PlatformAnalytics } from '../services/auth'

interface AnalyticsModalProps {
  isOpen: boolean
  onClose: () => void
}

export default function AnalyticsModal({
  isOpen,
  onClose,
}: AnalyticsModalProps) {
  const [data, setData] = useState<PlatformAnalytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadStats = async () => {
    setLoading(true)
    setError('')
    try {
      const stats = await getPlatformAnalytics()
      setData(stats)
    } catch {
      setError('Unable to load live platform analytics.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (isOpen) {
      void loadStats()
    }
  }, [isOpen])

  if (!isOpen) return null

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
      <div className="w-full max-w-2xl rounded-3xl bg-white p-6 sm:p-8 shadow-2xl max-h-[90vh] overflow-y-auto space-y-6">
        {/* HEADER */}
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-red-50 text-red-600">
              <TrendingUp size={24} />
            </div>
            <div>
              <h2 className="text-lg font-extrabold text-slate-900">
                BloodLife Platform Analytics & Impact
              </h2>
              <p className="text-xs text-slate-400">
                Live community health transparency metrics
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void loadStats()}
              disabled={loading}
              className="rounded-xl border border-slate-200 p-2 text-slate-500 hover:bg-slate-50 disabled:opacity-50"
              title="Refresh Analytics"
            >
              <RefreshCw size={15} className={loading ? 'animate-spin' : ''} />
            </button>

            <button
              type="button"
              onClick={onClose}
              className="rounded-xl p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              <X size={18} />
            </button>
          </div>
        </div>

        {/* BODY */}
        {loading ? (
          <div className="py-12 text-center space-y-3">
            <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-red-100 border-t-red-600" />
            <p className="text-xs font-medium text-slate-500">
              Aggregating live community metrics...
            </p>
          </div>
        ) : error || !data ? (
          <div className="py-8 text-center text-xs text-red-600">
            {error || 'Unable to load statistics.'}
          </div>
        ) : (
          <div className="space-y-6 text-xs">
            {/* TOP 3 IMPACT METRICS */}
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="rounded-2xl border border-red-100 bg-red-50/60 p-4">
                <span className="text-[11px] font-bold uppercase tracking-wider text-red-600">
                  Total Donors
                </span>
                <p className="mt-2 text-3xl font-extrabold text-slate-900">
                  {data.donors.total_registered}
                </p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {data.donors.currently_available} currently available
                </p>
              </div>

              <div className="rounded-2xl border border-emerald-100 bg-emerald-50/60 p-4">
                <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-700">
                  Units Fulfilled
                </span>
                <p className="mt-2 text-3xl font-extrabold text-slate-900">
                  {data.requests.units_fulfilled}
                </p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {data.requests.fulfillment_rate_percent}% fulfillment rate
                </p>
              </div>

              <div className="rounded-2xl border border-blue-100 bg-blue-50/60 p-4">
                <span className="text-[11px] font-bold uppercase tracking-wider text-blue-700">
                  Verified Certificates
                </span>
                <p className="mt-2 text-3xl font-extrabold text-slate-900">
                  {data.impact.e_certificates_issued}
                </p>
                <p className="mt-1 text-[11px] text-slate-500">
                  Issued across {data.impact.cities_covered} cities
                </p>
              </div>
            </div>

            {/* BLOOD GROUP INVENTORY DISTRIBUTION */}
            <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-5 space-y-3">
              <h3 className="font-bold text-slate-900 flex items-center gap-2">
                <Droplets size={16} className="text-red-600" />
                Registered Donor Blood Group Distribution
              </h3>

              <div className="grid grid-cols-4 sm:grid-cols-8 gap-2">
                {Object.entries(data.donors.distribution_by_group).map(([group, count]) => (
                  <div
                    key={group}
                    className="rounded-xl border border-slate-200 bg-white p-2.5 text-center shadow-2xs"
                  >
                    <span className="font-extrabold text-red-600 text-sm">
                      {group}
                    </span>
                    <p className="mt-1 text-[11px] font-bold text-slate-700">
                      {count}
                    </p>
                    <p className="text-[9px] text-slate-400">donors</p>
                  </div>
                ))}
              </div>
            </div>

            {/* REQUESTS & MUNICIPALITIES */}
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-2xl border border-slate-100 bg-white p-4 space-y-2">
                <h4 className="font-bold text-slate-800 flex items-center gap-1.5">
                  <Activity size={15} className="text-red-600" />
                  Emergency Broadcast Metrics
                </h4>
                <div className="space-y-1.5 text-slate-600 pt-1">
                  <div className="flex justify-between">
                    <span>Total Broadcast Requests:</span>
                    <strong className="text-slate-900">{data.requests.total_broadcast}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span>Fully Fulfilled Requests:</span>
                    <strong className="text-emerald-700">{data.requests.fully_fulfilled}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span>Total Units Requested:</span>
                    <strong className="text-slate-900">{data.requests.units_requested}</strong>
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-100 bg-white p-4 space-y-2">
                <h4 className="font-bold text-slate-800 flex items-center gap-1.5">
                  <MapPin size={15} className="text-red-600" />
                  Top Active Municipalities
                </h4>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {data.impact.top_active_cities.length > 0 ? (
                    data.impact.top_active_cities.map((city) => (
                      <span
                        key={city}
                        className="rounded-lg bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700"
                      >
                        {city}
                      </span>
                    ))
                  ) : (
                    <span className="text-slate-400">Serving community locations</span>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        <div className="pt-2 text-right">
          <button
            type="button"
            onClick={onClose}
            className="rounded-xl bg-slate-900 px-5 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-slate-800"
          >
            Close Analytics
          </button>
        </div>
      </div>
    </div>
  )
}
