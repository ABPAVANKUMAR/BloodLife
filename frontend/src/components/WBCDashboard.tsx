import { useState, useEffect } from 'react'
import {
  Activity,
  PlusCircle,
  Calendar,
  Building,
  CheckCircle2,
  AlertTriangle,
  Trash2,
  Info,
  TrendingUp,
  FileText,
  X,
} from 'lucide-react'
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from 'recharts'
import {
  getWBCRecords,
  createWBCRecord,
  deleteWBCRecord,
  type WBCRecord,
  type WBCRecordInput,
} from '../services/wbc'

// Educational Sample Data (Distinctly separated)
const educationalReferenceRange = {
  min: 4000,
  max: 11000,
}

const sampleDifferential = [
  { name: 'Neutrophils', value: 60, range: '40–70%', color: 'bg-blue-500' },
  { name: 'Lymphocytes', value: 30, range: '20–40%', color: 'bg-green-500' },
  { name: 'Monocytes', value: 6, range: '2–8%', color: 'bg-purple-500' },
  { name: 'Eosinophils', value: 3, range: '1–4%', color: 'bg-orange-500' },
  { name: 'Basophils', value: 1, range: '0–1%', color: 'bg-pink-500' },
]

const sampleHistory = [
  { date: '2026-08-15', count: 6800 },
  { date: '2026-09-20', count: 7400 },
  { date: '2026-10-18', count: 8100 },
  { date: '2026-11-10', count: 7200 },
]

export default function WBCDashboard() {
  const [activeTab, setActiveTab] = useState<'my_records' | 'educational'>('my_records')
  const [records, setRecords] = useState<WBCRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [successMessage, setSuccessMessage] = useState('')
  const [formOpen, setFormOpen] = useState(false)

  // Form state
  const [formData, setFormData] = useState<WBCRecordInput>(() => ({
    test_date: new Date().toISOString().split('T')[0],
    total_wbc_count: 7000,
    ref_range_min: 4000,
    ref_range_max: 11000,
    lab_name: '',
    neutrophils_percent: undefined,
    lymphocytes_percent: undefined,
    monocytes_percent: undefined,
    eosinophils_percent: undefined,
    basophils_percent: undefined,
    notes: '',
  }))

  const loadRecords = async () => {
    setLoading(true)
    setError('')
    try {
      const data = await getWBCRecords()
      setRecords(data)
    } catch (err: unknown) {
      console.error('Failed to load WBC records:', err)
      setError('Could not load your WBC records. Please check the backend connection.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadRecords()
  }, [])

  const handleFormSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    setSuccessMessage('')

    if (formData.total_wbc_count <= 0) {
      setError('Please enter a valid WBC count.')
      setSaving(false)
      return
    }

    if (formData.ref_range_max <= formData.ref_range_min) {
      setError('Reference range maximum must be greater than minimum.')
      setSaving(false)
      return
    }

    try {
      const saved = await createWBCRecord({
        ...formData,
        lab_name: formData.lab_name?.trim() || null,
        notes: formData.notes?.trim() || null,
      })

      setRecords((prev) => [saved, ...prev])
      setSuccessMessage('Lab result saved successfully.')
      setFormOpen(false)

      // Reset form with default today's date
      setFormData({
        test_date: new Date().toISOString().split('T')[0],
        total_wbc_count: 7000,
        ref_range_min: 4000,
        ref_range_max: 11000,
        lab_name: '',
        neutrophils_percent: undefined,
        lymphocytes_percent: undefined,
        monocytes_percent: undefined,
        eosinophils_percent: undefined,
        basophils_percent: undefined,
        notes: '',
      })
    } catch (err: unknown) {
      const message =
        typeof err === 'object' && err !== null && 'response' in err
          ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined
      setError(typeof message === 'string' ? message : 'Failed to save WBC record.')
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this lab record?')) {
      return
    }

    try {
      await deleteWBCRecord(id)
      setRecords((prev) => prev.filter((r) => r.id !== id))
      setSuccessMessage('Record removed.')
    } catch (err: unknown) {
      console.error('Delete failed:', err)
      setError('Failed to delete the record.')
    }
  }

  const latestRecord = records.length > 0 ? records[0] : null

  // Chart data sorted chronologically
  const chartData = [...records]
    .sort((a, b) => new Date(a.test_date).getTime() - new Date(b.test_date).getTime())
    .map((r) => ({
      date: r.test_date,
      count: r.total_wbc_count,
      refMin: r.ref_range_min,
      refMax: r.ref_range_max,
      lab: r.lab_name || 'Lab',
    }))

  return (
    <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
      {/* Header and Tab Selector */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <div className="rounded-xl bg-red-50 p-2 text-red-600">
              <Activity size={24} />
            </div>
            <h2 className="text-2xl font-bold text-slate-900">
              WBC Health Dashboard
            </h2>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            White Blood Cell monitoring, verified laboratory records, and trend tracking.
          </p>
        </div>

        {/* Tab Controls */}
        <div className="flex rounded-xl bg-slate-100 p-1">
          <button
            type="button"
            onClick={() => setActiveTab('my_records')}
            className={`rounded-lg px-4 py-2 text-xs font-bold transition ${activeTab === 'my_records'
              ? 'bg-white text-red-600 shadow-sm'
              : 'text-slate-600 hover:text-slate-900'
              }`}
          >
            My Lab Records ({records.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('educational')}
            className={`rounded-lg px-4 py-2 text-xs font-bold transition ${activeTab === 'educational'
              ? 'bg-white text-red-600 shadow-sm'
              : 'text-slate-600 hover:text-slate-900'
              }`}
          >
            Sample & Reference Guide
          </button>
        </div>
      </div >

      {/* Mandatory Medical Disclaimer */}
      <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs leading-5 text-amber-900">
        <div className="flex items-start gap-2.5">
          <Info className="mt-0.5 shrink-0 text-amber-600" size={17} />
          <div>
            <span className="font-semibold">Clinical Notice & Non-Diagnostic Disclaimer: </span>
            This dashboard is an informational health tracking tool and does not provide clinical or medical diagnoses. Normal reference intervals vary significantly between diagnostic laboratories, instrumentation, age, and health conditions. Always consult a licensed medical doctor or clinical pathologist for interpretation of your laboratory test reports.
          </div>
        </div>
      </div>

      {/* Success Notification */}
      {successMessage && (
        <div className="mt-4 flex items-center justify-between rounded-xl bg-emerald-50 p-3 text-xs font-semibold text-emerald-800">
          <span>{successMessage}</span>
          <button type="button" onClick={() => setSuccessMessage('')}>
            <X size={14} />
          </button>
        </div>
      )}

      {/* Error Notification */}
      {error && (
        <div className="mt-4 flex items-center justify-between rounded-xl bg-red-50 p-3 text-xs font-semibold text-red-700">
          <span>{error}</span>
          <button type="button" onClick={() => setError('')}>
            <X size={14} />
          </button>
        </div>
      )}

      {/* TAB 1: USER'S REAL LAB RECORDS */}
      {activeTab === 'my_records' && (
        <div className="mt-6 space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-lg font-bold text-slate-900">
                Personal Laboratory Records
              </h3>
              <p className="text-xs text-slate-500">
                Encrypted and securely associated with your authenticated account.
              </p>
            </div>

            <button
              type="button"
              onClick={() => setFormOpen(!formOpen)}
              className="inline-flex items-center gap-2 rounded-xl bg-red-600 px-4 py-2.5 text-xs font-bold text-white shadow-sm transition hover:bg-red-700"
            >
              {formOpen ? <X size={16} /> : <PlusCircle size={16} />}
              {formOpen ? 'Cancel' : 'Add New Lab Result'}
            </button>
          </div>

          {/* Add Result Form */}
          {formOpen && (
            <form
              onSubmit={handleFormSubmit}
              className="rounded-2xl border border-red-100 bg-red-50/30 p-5 transition sm:p-6"
            >
              <h4 className="text-sm font-bold text-slate-900">
                Enter Actual WBC Laboratory Result
              </h4>
              <p className="mt-0.5 text-xs text-slate-500">
                Copy figures directly from your official CBC/Hemogram laboratory report.
              </p>

              <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Test Date *
                  </label>
                  <div className="relative">
                    <Calendar className="absolute left-3 top-2.5 text-slate-400" size={16} />
                    <input
                      type="date"
                      required
                      value={formData.test_date}
                      onChange={(e) => setFormData({ ...formData, test_date: e.target.value })}
                      className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs outline-none focus:border-red-500"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Total WBC Count (cells/µL) *
                  </label>
                  <input
                    type="number"
                    required
                    min="100"
                    max="200000"
                    step="50"
                    value={formData.total_wbc_count}
                    onChange={(e) =>
                      setFormData({ ...formData, total_wbc_count: Number(e.target.value) })
                    }
                    placeholder="e.g. 7400"
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs outline-none focus:border-red-500"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Lab Ref Min (cells/µL)
                  </label>
                  <input
                    type="number"
                    required
                    min="0"
                    value={formData.ref_range_min}
                    onChange={(e) =>
                      setFormData({ ...formData, ref_range_min: Number(e.target.value) })
                    }
                    placeholder="4000"
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs outline-none focus:border-red-500"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Lab Ref Max (cells/µL)
                  </label>
                  <input
                    type="number"
                    required
                    min="100"
                    value={formData.ref_range_max}
                    onChange={(e) =>
                      setFormData({ ...formData, ref_range_max: Number(e.target.value) })
                    }
                    placeholder="11000"
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs outline-none focus:border-red-500"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Laboratory Name (Optional)
                  </label>
                  <div className="relative">
                    <Building className="absolute left-3 top-2.5 text-slate-400" size={16} />
                    <input
                      type="text"
                      value={formData.lab_name || ''}
                      onChange={(e) => setFormData({ ...formData, lab_name: e.target.value })}
                      placeholder="e.g. Apollo Diagnostics, Dr. Lal PathLabs"
                      className="w-full rounded-xl border border-slate-200 bg-white py-2 pl-9 pr-3 text-xs outline-none focus:border-red-500"
                    />
                  </div>
                </div>

                <div className="sm:col-span-2">
                  <label className="mb-1 block text-xs font-semibold text-slate-700">
                    Clinical Notes (Optional)
                  </label>
                  <input
                    type="text"
                    value={formData.notes || ''}
                    onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                    placeholder="e.g. Routine annual physical, post-viral test"
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs outline-none focus:border-red-500"
                  />
                </div>
              </div>

              {/* Optional Differential Percentages */}
              <div className="mt-4 border-t border-red-100 pt-3">
                <p className="text-xs font-bold text-slate-700">
                  Optional Differential Counts (%)
                </p>
                <div className="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-5">
                  <div>
                    <label className="block text-[11px] text-slate-500">Neutrophils %</label>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      value={formData.neutrophils_percent ?? ''}
                      onChange={(e) =>
                        setFormData({
                          ...formData,
                          neutrophils_percent: e.target.value ? Number(e.target.value) : undefined,
                        })
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white p-1.5 text-xs outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] text-slate-500">Lymphocytes %</label>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      value={formData.lymphocytes_percent ?? ''}
                      onChange={(e) =>
                        setFormData({
                          ...formData,
                          lymphocytes_percent: e.target.value ? Number(e.target.value) : undefined,
                        })
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white p-1.5 text-xs outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] text-slate-500">Monocytes %</label>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      value={formData.monocytes_percent ?? ''}
                      onChange={(e) =>
                        setFormData({
                          ...formData,
                          monocytes_percent: e.target.value ? Number(e.target.value) : undefined,
                        })
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white p-1.5 text-xs outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] text-slate-500">Eosinophils %</label>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      value={formData.eosinophils_percent ?? ''}
                      onChange={(e) =>
                        setFormData({
                          ...formData,
                          eosinophils_percent: e.target.value ? Number(e.target.value) : undefined,
                        })
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white p-1.5 text-xs outline-none"
                    />
                  </div>

                  <div>
                    <label className="block text-[11px] text-slate-500">Basophils %</label>
                    <input
                      type="number"
                      min="0"
                      max="100"
                      step="0.1"
                      value={formData.basophils_percent ?? ''}
                      onChange={(e) =>
                        setFormData({
                          ...formData,
                          basophils_percent: e.target.value ? Number(e.target.value) : undefined,
                        })
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white p-1.5 text-xs outline-none"
                    />
                  </div>
                </div>
              </div>

              <div className="mt-5 flex justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setFormOpen(false)}
                  className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="rounded-xl bg-red-600 px-5 py-2 text-xs font-bold text-white shadow-sm hover:bg-red-700 disabled:opacity-60"
                >
                  {saving ? 'Saving...' : 'Save Result to Database'}
                </button>
              </div>
            </form>
          )}

          {/* Records Summary Cards */}
          {latestRecord && (
            <div className="grid gap-4 md:grid-cols-3">
              <div className="rounded-2xl border border-slate-200 bg-slate-50/60 p-5">
                <span className="text-xs font-semibold text-slate-500">Latest WBC Count</span>
                <p className="mt-2 text-3xl font-extrabold text-slate-900">
                  {latestRecord.total_wbc_count.toLocaleString('en-IN')}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  cells/µL · Test Date: {latestRecord.test_date}
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-slate-50/60 p-5">
                <span className="text-xs font-semibold text-slate-500">Lab Reference Range</span>
                <p className="mt-2 text-2xl font-bold text-slate-900">
                  {latestRecord.ref_range_min.toLocaleString('en-IN')} – {latestRecord.ref_range_max.toLocaleString('en-IN')}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {latestRecord.lab_name ? `Reported by ${latestRecord.lab_name}` : 'Standard lab interval'}
                </p>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-slate-50/60 p-5">
                <span className="text-xs font-semibold text-slate-500">Evaluation Status</span>
                <div className="mt-2 flex items-center gap-2">
                  {latestRecord.status === 'Within reference range' ? (
                    <>
                      <CheckCircle2 className="text-emerald-600" size={24} />
                      <span className="text-lg font-bold text-emerald-700">Normal Range</span>
                    </>
                  ) : (
                    <>
                      <AlertTriangle className="text-amber-600" size={24} />
                      <span className="text-lg font-bold text-amber-700">{latestRecord.status}</span>
                    </>
                  )}
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  Relative to specified lab thresholds
                </p>
              </div>
            </div>
          )}

          {/* Historical Trend Chart */}
          {chartData.length > 0 && (
            <div className="rounded-2xl border border-slate-200 p-5">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h4 className="text-sm font-bold text-slate-900">
                    WBC Count Trend Over Time
                  </h4>
                  <p className="text-xs text-slate-500">
                    Plotted with lab reference limits (4,000 – 11,000 cells/µL)
                  </p>
                </div>
                <TrendingUp className="text-red-600" size={18} />
              </div>

              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={chartData} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                    <YAxis
                      domain={['auto', 'auto']}
                      tick={{ fontSize: 11 }}
                      tickFormatter={(val) => val.toLocaleString('en-IN')}
                    />
                    <Tooltip
                      formatter={(value: any) => [`${Number(value).toLocaleString('en-IN')} cells/µL`, 'WBC Count']}
                      labelFormatter={(label) => `Date: ${label}`}
                    />
                    <ReferenceLine y={4000} stroke="#94a3b8" strokeDasharray="4 4" label={{ value: 'Min Ref (4000)', fontSize: 10, fill: '#64748b' }} />
                    <ReferenceLine y={11000} stroke="#94a3b8" strokeDasharray="4 4" label={{ value: 'Max Ref (11000)', fontSize: 10, fill: '#64748b' }} />
                    <Line
                      type="monotone"
                      dataKey="count"
                      stroke="#dc2626"
                      strokeWidth={2.5}
                      dot={{ r: 5, fill: '#dc2626' }}
                      activeDot={{ r: 7 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* Historical Records Table */}
          <div className="rounded-2xl border border-slate-200 overflow-hidden">
            <div className="bg-slate-50 px-5 py-3.5 border-b border-slate-200 flex justify-between items-center">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Logged Laboratory Reports ({records.length})
              </h4>
            </div>

            {loading ? (
              <div className="p-8 text-center text-xs text-slate-500">
                Loading lab records...
              </div>
            ) : records.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-100 bg-white text-slate-500">
                    <tr>
                      <th className="px-4 py-3 font-semibold">Test Date</th>
                      <th className="px-4 py-3 font-semibold">WBC Count</th>
                      <th className="px-4 py-3 font-semibold">Lab Range</th>
                      <th className="px-4 py-3 font-semibold">Status</th>
                      <th className="px-4 py-3 font-semibold">Laboratory</th>
                      <th className="px-4 py-3 font-semibold">Differential</th>
                      <th className="px-4 py-3 text-right font-semibold">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 bg-white">
                    {records.map((r) => (
                      <tr key={r.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3 font-medium text-slate-800">
                          {r.test_date}
                        </td>
                        <td className="px-4 py-3 font-bold text-red-600">
                          {r.total_wbc_count.toLocaleString('en-IN')} cells/µL
                        </td>
                        <td className="px-4 py-3 text-slate-600">
                          {r.ref_range_min.toLocaleString('en-IN')} – {r.ref_range_max.toLocaleString('en-IN')}
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${r.status === 'Within reference range'
                              ? 'bg-emerald-50 text-emerald-700'
                              : 'bg-amber-50 text-amber-700'
                              }`}
                          >
                            {r.status}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-slate-600">
                          {r.lab_name || '—'}
                        </td>
                        <td className="px-4 py-3 text-[11px] text-slate-500">
                          {r.neutrophils_percent != null
                            ? `N: ${r.neutrophils_percent}% · L: ${r.lymphocytes_percent ?? '—'}%`
                            : 'Not recorded'}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <button
                            type="button"
                            onClick={() => void handleDelete(r.id)}
                            className="rounded p-1 text-slate-400 hover:text-red-600"
                            title="Delete entry"
                          >
                            <Trash2 size={15} />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-8 text-center text-slate-500">
                <FileText className="mx-auto text-slate-300" size={32} />
                <p className="mt-2 text-sm font-semibold text-slate-700">No lab results saved yet</p>
                <p className="mt-1 text-xs text-slate-400">
                  Click &quot;Add New Lab Result&quot; above to record your first CBC/WBC laboratory report.
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: EDUCATIONAL SAMPLE GUIDE (CLEARLY LABELED AS SAMPLE DATA) */}
      {activeTab === 'educational' && (
        <div className="mt-6 space-y-6">
          <div className="rounded-xl border border-blue-200 bg-blue-50/70 p-4">
            <div className="flex items-center gap-2 font-bold text-blue-900">
              <span className="rounded bg-blue-600 px-2 py-0.5 text-xs text-white">
                DEMO / EDUCATIONAL GUIDE ONLY
              </span>
              <span>Understanding WBC Counts and Differentials</span>
            </div>
            <p className="mt-1.5 text-xs leading-5 text-blue-800">
              The figures below are illustrative model values meant to help you understand CBC test reports. They are NOT patient results.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-2xl border border-slate-200 p-5">
              <span className="text-xs text-slate-500">Illustrative Sample Count</span>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">7,500</p>
              <p className="mt-1 text-xs text-slate-400">Cells/µL · Demo figure</p>
            </div>

            <div className="rounded-2xl border border-slate-200 p-5">
              <span className="text-xs text-slate-500">Typical Adult Interval</span>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {educationalReferenceRange.min.toLocaleString('en-IN')} – {educationalReferenceRange.max.toLocaleString('en-IN')}
              </p>
              <p className="mt-1 text-xs text-slate-400">Cells/µL · Differs by laboratory</p>
            </div>

            <div className="rounded-2xl border border-slate-200 p-5">
              <span className="text-xs text-slate-500">Sample Evaluation</span>
              <div className="mt-2 flex items-center gap-2">
                <CheckCircle2 className="text-emerald-600" size={22} />
                <span className="font-bold text-emerald-700">Within Standard Range</span>
              </div>
              <p className="mt-1 text-xs text-slate-400">Educational demonstration</p>
            </div>
          </div>

          {/* Differential explanation */}
          <div className="rounded-2xl border border-slate-200 p-5">
            <h4 className="text-sm font-bold text-slate-900">
              Five-Part WBC Differential Overview
            </h4>
            <p className="text-xs text-slate-500">
              White blood cells consist of five distinct subtypes that defend the body against different types of pathogens:
            </p>

            <div className="mt-5 space-y-4">
              {sampleDifferential.map((item) => (
                <div key={item.name}>
                  <div className="mb-1 flex justify-between text-xs">
                    <span className="font-semibold text-slate-700">{item.name}</span>
                    <span className="text-slate-500">
                      Sample: {item.value}% · Typical Range: {item.range}
                    </span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full bg-slate-100">
                    <div className={`h-full rounded-full ${item.color}`} style={{ width: `${item.value}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Sample History Demo */}
          <div className="rounded-2xl border border-slate-200 p-5">
            <h4 className="text-sm font-bold text-slate-900">
              Sample History Log (Illustrative Demo)
            </h4>
            <div className="mt-3 space-y-2">
              {sampleHistory.map((s) => (
                <div key={s.date} className="flex items-center justify-between rounded-xl bg-slate-50 p-3 text-xs">
                  <span className="font-medium text-slate-600">{s.date}</span>
                  <span className="font-bold text-slate-900">
                    {s.count.toLocaleString('en-IN')} cells/µL
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
