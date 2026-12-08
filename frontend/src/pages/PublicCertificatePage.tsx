import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import {
  ShieldCheck,
  Award,
  AlertTriangle,
  Building,
  Calendar,
  Droplets,
  ArrowLeft,
  CheckCircle2,
  Lock,
  Ban,
} from 'lucide-react'
import {
  publicVerifyCertificate,
  type PublicCertificateVerify,
} from '../services/lifecycle'

export default function PublicCertificatePage() {
  const { code } = useParams<{ code: string }>()
  const [certificate, setCertificate] = useState<PublicCertificateVerify | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!code) {
      setError('No certificate verification code provided in URL.')
      setLoading(false)
      return
    }

    const verify = async () => {
      setLoading(true)
      setError('')
      try {
        const cert = await publicVerifyCertificate(code)
        setCertificate(cert)
      } catch (err: unknown) {
        const message =
          typeof err === 'object' && err !== null && 'response' in err
            ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
            : undefined
        setError(
          typeof message === 'string'
            ? message
            : 'Unable to verify certificate. The certificate record was not found or is invalid.'
        )
      } finally {
        setLoading(false)
      }
    }

    void verify()
  }, [code])

  const isRevoked = certificate?.status === 'REVOKED' || certificate?.is_valid === false

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex flex-col">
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
                Digital Certificate Verification Portal
              </p>
            </div>
          </Link>

          <Link
            to="/"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
          >
            <ArrowLeft size={14} />
            Back to Home
          </Link>
        </div>
      </header>

      {/* MAIN CONTENT */}
      <main className="flex-1 flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-2xl">
          {loading ? (
            <div className="rounded-3xl border border-slate-100 bg-white p-12 text-center shadow-sm">
              <div className="mx-auto h-12 w-12 animate-spin rounded-full border-4 border-red-100 border-t-red-600" />
              <h2 className="mt-4 text-base font-bold text-slate-800">
                Verifying Certificate Authenticity...
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Querying BloodLife permanent donation registry
              </p>
            </div>
          ) : error || !certificate ? (
            <div className="rounded-3xl border border-red-100 bg-white p-8 text-center shadow-sm sm:p-12">
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-red-50 text-red-600">
                <AlertTriangle size={32} />
              </div>
              <h2 className="mt-4 text-xl font-bold text-slate-900">
                Certificate Verification Failed
              </h2>
              <p className="mx-auto mt-2 max-w-md text-xs leading-6 text-slate-500">
                {error ||
                  'The verification code provided does not match any authenticated blood donation certificate in the BloodLife registry.'}
              </p>

              <div className="mt-6 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-left text-xs text-slate-600 space-y-1.5">
                <p className="font-bold text-slate-800">Possible reasons:</p>
                <ul className="list-disc pl-5 space-y-1 text-slate-500">
                  <li>The verification URL or QR code is incomplete or corrupted.</li>
                  <li>The donation has not yet completed the two-stage verification lifecycle.</li>
                  <li>The certificate record does not exist in the official database.</li>
                </ul>
              </div>

              <div className="mt-8">
                <Link
                  to="/"
                  className="inline-flex items-center gap-2 rounded-xl bg-red-600 px-6 py-3 text-xs font-bold text-white shadow-sm hover:bg-red-700"
                >
                  <ArrowLeft size={14} />
                  Return to BloodLife Platform
                </Link>
              </div>
            </div>
          ) : (
            <div className={`rounded-3xl border-2 bg-white shadow-xl overflow-hidden ${
              isRevoked ? 'border-red-500' : 'border-emerald-500/40'
            }`}>
              {/* TOP BANNER */}
              <div className={`px-6 py-5 text-white ${
                isRevoked
                  ? 'bg-gradient-to-r from-red-700 to-rose-900'
                  : 'bg-gradient-to-r from-emerald-600 to-teal-700'
              }`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/20 backdrop-blur-sm">
                      {isRevoked ? (
                        <Ban size={28} className="text-white" />
                      ) : (
                        <ShieldCheck size={28} className="text-white" />
                      )}
                    </div>
                    <div>
                      <div className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider ${
                        isRevoked ? 'bg-red-950/60 text-white' : 'bg-white/20 text-white'
                      }`}>
                        {isRevoked ? (
                          <>
                            <AlertTriangle size={13} />
                            REVOKED CERTIFICATE
                          </>
                        ) : (
                          <>
                            <CheckCircle2 size={13} />
                            Authentic & Verified Record
                          </>
                        )}
                      </div>
                      <h1 className="mt-1 text-xl font-extrabold tracking-tight">
                        {isRevoked ? 'Certificate Officially Revoked' : 'Blood Donation Certificate'}
                      </h1>
                    </div>
                  </div>

                  <Award size={36} className="text-white/40 hidden sm:block" />
                </div>
              </div>

              {/* REVOCATION WARNING ALERT */}
              {isRevoked && (
                <div className="border-b border-red-200 bg-red-50 p-5 text-xs text-red-900 space-y-1">
                  <div className="flex items-center gap-2 font-black text-red-700 uppercase tracking-wide">
                    <AlertTriangle size={16} />
                    <span>Official Notice: This Certificate Has Been Revoked</span>
                  </div>
                  <p className="leading-relaxed">
                    This certificate is no longer valid. It was officially revoked by BloodLife administration.
                  </p>
                  {certificate.revocation_reason && (
                    <p className="font-semibold text-red-800 pt-1">
                      Reason for revocation: &quot;{certificate.revocation_reason}&quot;
                    </p>
                  )}
                  {certificate.revoked_at && (
                    <p className="text-[11px] text-red-600">
                      Revocation recorded: {new Date(certificate.revoked_at).toLocaleString()}
                    </p>
                  )}
                </div>
              )}

              {/* CERTIFICATE DETAILS */}
              <div className="p-6 sm:p-8 space-y-6">
                {/* DONOR NAME & RECORD ID */}
                <div className="border-b border-slate-100 pb-5">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">
                    Recognized Voluntary Donor
                  </span>
                  <h2 className="mt-1 text-2xl font-extrabold text-slate-900">
                    {certificate.donor_name}
                  </h2>
                  <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                    <span className="font-semibold text-slate-700">
                      Cert #{certificate.certificate_number}
                    </span>
                    <span>•</span>
                    <span>Code: {certificate.verification_code}</span>
                  </div>
                </div>

                {/* KEY STATS GRID */}
                <div className="grid gap-4 sm:grid-cols-2 text-xs">
                  <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
                    <div className="flex items-center gap-2 text-slate-500">
                      <Calendar size={15} />
                      <span className="font-semibold uppercase tracking-wider text-[10px]">
                        Donation Date
                      </span>
                    </div>
                    <p className="mt-2 text-sm font-bold text-slate-900">
                      {new Date(certificate.donation_date).toLocaleDateString('en-US', {
                        year: 'numeric',
                        month: 'long',
                        day: 'numeric',
                      })}
                    </p>
                  </div>

                  <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4">
                    <div className="flex items-center gap-2 text-slate-500">
                      <Droplets size={15} className="text-red-600" />
                      <span className="font-semibold uppercase tracking-wider text-[10px]">
                        Blood Group / Units
                      </span>
                    </div>
                    <p className="mt-2 text-sm font-extrabold text-red-600">
                      {certificate.blood_group || 'O+'} · {certificate.units_donated || 1} Unit(s)
                    </p>
                  </div>

                  <div className="rounded-2xl border border-slate-100 bg-slate-50/70 p-4 sm:col-span-2">
                    <div className="flex items-center gap-2 text-slate-500">
                      <Building size={15} />
                      <span className="font-semibold uppercase tracking-wider text-[10px]">
                        Hospital / Blood Center
                      </span>
                    </div>
                    <p className="mt-1 text-sm font-bold text-slate-900">
                      {certificate.hospital_name}
                    </p>
                    <p className="text-slate-500 mt-0.5">
                      {certificate.hospital_location}
                    </p>
                  </div>
                </div>

                {/* VERIFICATION METADATA */}
                <div className={`rounded-2xl border p-4 text-xs ${
                  isRevoked
                    ? 'border-red-200 bg-red-50 text-red-900'
                    : 'border-emerald-100 bg-emerald-50/60 text-emerald-900'
                }`}>
                  <div className="flex items-center justify-between">
                    <span className="font-bold">Verification Outcome:</span>
                    <span className={`inline-flex items-center gap-1 font-extrabold uppercase ${
                      isRevoked ? 'text-red-700' : 'text-emerald-700'
                    }`}>
                      {isRevoked ? <Ban size={14} /> : <CheckCircle2 size={14} />}
                      {certificate.status === 'REVOKED' ? 'REVOKED' : certificate.verification_status}
                    </span>
                  </div>
                  <div className="mt-2 flex items-center justify-between">
                    <span>Issuing Authority:</span>
                    <span className="font-semibold">{certificate.issuer}</span>
                  </div>
                  <div className="mt-1 flex items-center justify-between">
                    <span>Issued Timestamp:</span>
                    <span>
                      {new Date(certificate.issued_at).toLocaleString('en-US', {
                        year: 'numeric',
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                    </span>
                  </div>
                </div>

                {/* PRIVACY & NON-DIAGNOSTIC NOTICE */}
                <div className="space-y-3 rounded-2xl border border-slate-200 bg-slate-50 p-4 text-[11px] leading-5 text-slate-500">
                  <div className="flex items-start gap-2 text-slate-700 font-semibold">
                    <Lock size={14} className="mt-0.5 shrink-0 text-slate-400" />
                    <span>Donor Privacy Protection</span>
                  </div>
                  <p>
                    In accordance with BloodLife privacy standards, personal donor contact details and residential coordinates are protected and never revealed via public verification endpoints.
                  </p>

                  <div className="border-t border-slate-200/60 pt-2.5">
                    <span className="font-semibold text-slate-700">Official Disclaimer:</span>
                    <p className="mt-0.5">
                      {certificate.disclaimer ||
                        'This digital verification confirms voluntary blood donation participation recorded on BloodLife. It is issued for recognition and community verification and is distinct from hospital clinical diagnostic documentation.'}
                    </p>
                  </div>
                </div>

                <div className="pt-2 text-center">
                  <Link
                    to="/"
                    className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-6 py-2.5 text-xs font-bold text-white hover:bg-slate-800 shadow-sm"
                  >
                    Learn About BloodLife
                  </Link>
                </div>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* FOOTER */}
      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-400">
        © 2026 BloodLife Digital Health Registry · All Rights Reserved
      </footer>
    </div>
  )
}
