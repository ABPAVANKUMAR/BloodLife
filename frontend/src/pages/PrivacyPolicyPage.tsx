import { Link } from 'react-router-dom'
import { Droplets, ShieldCheck, ArrowLeft, Lock, EyeOff, MapPin, Database, Trash2 } from 'lucide-react'

export default function PrivacyPolicyPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex flex-col justify-between">
      {/* HEADER */}
      <header className="border-b border-slate-200 bg-white sticky top-0 z-10">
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
                Community Blood Network
              </p>
            </div>
          </Link>

          <Link
            to="/dashboard"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <ArrowLeft size={14} />
            Back to Dashboard
          </Link>
        </div>
      </header>

      {/* CONTENT */}
      <main className="flex-1 max-w-4xl mx-auto w-full px-5 py-10 space-y-8">
        <div className="rounded-3xl border border-slate-100 bg-white p-6 sm:p-10 shadow-sm space-y-6">
          <div className="flex items-center gap-3 border-b border-slate-100 pb-5">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-red-50 text-red-600">
              <ShieldCheck size={26} />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold text-slate-900">
                Privacy Policy
              </h1>
              <p className="text-xs text-slate-400">
                Last updated: November 2026 · Committed to Donor Confidentiality & Data Protection
              </p>
            </div>
          </div>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Lock size={16} className="text-red-600" />
              1. Our Foundational Privacy Principle
            </h2>
            <p>
              BloodLife was created with an uncompromising commitment to individual privacy. Voluntary blood donors step forward to help their communities in moments of critical need. We believe that protecting donor privacy is fundamental to fostering a trusted, life-saving community.
            </p>
          </section>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <EyeOff size={16} className="text-red-600" />
              2. Strict Protection of Personal Contact Information
            </h2>
            <p>
              <strong>We never publicly disclose donor telephone numbers or residential street addresses.</strong>
            </p>
            <ul className="list-disc pl-5 space-y-1.5 text-slate-600">
              <li>
                <strong>Public Maps & Discovery:</strong> Nearby donor maps display only anonymized donor profile markers (showing blood group, municipality, and approximate distance). No name, phone number, or exact coordinates are revealed.
              </li>
              <li>
                <strong>Public E-Certificates:</strong> Digital verification URLs and QR codes reveal only the donor's full name, donation date, hospital name, and unique certificate serial number. Private contact coordinates remain strictly masked.
              </li>
            </ul>
          </section>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <MapPin size={16} className="text-red-600" />
              3. Geolocation & Discovery Consent
            </h2>
            <p>
              Donors choose whether to enable <em>Discovery Consent</em>. When consent is enabled, the platform utilizes latitude and longitude coordinates strictly to calculate straight-line distances (in kilometers) to hospital emergency requests. Donors can pause their availability or disable discovery consent at any time from their profile dashboard.
            </p>
          </section>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Database size={16} className="text-red-600" />
              4. Health Data & Laboratory WBC Intelligence
            </h2>
            <p>
              White Blood Cell (WBC) records entered by users are strictly isolated to their authenticated private account. BloodLife does not sell, market, or share personal laboratory metrics with advertisers or external data brokers.
            </p>
          </section>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Trash2 size={16} className="text-red-600" />
              5. Self-Service Account & Data Erasure
            </h2>
            <p>
              Users possess the absolute right to delete their accounts. Through the Account Settings menu, typing the confirmation phrase permanently purges the user's profile, active commitments, notifications, and private health records from the database.
            </p>
          </section>
        </div>
      </main>

      {/* FOOTER */}
      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-400">
        © {new Date().getFullYear()} BloodLife Humanitarian Platform · All Rights Reserved
      </footer>
    </div>
  )
}
