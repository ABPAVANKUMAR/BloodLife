import { Link } from 'react-router-dom'
import { Droplets, FileText, ArrowLeft, HeartHandshake, AlertCircle, Ban, Award } from 'lucide-react'

export default function TermsPage() {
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
              <FileText size={26} />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold text-slate-900">
                Terms of Service & Community Charter
              </h1>
              <p className="text-xs text-slate-400">
                Effective: November 2026 · Ethical Guidelines for Voluntary Blood Donation
              </p>
            </div>
          </div>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Ban size={16} className="text-red-600" />
              1. Voluntary, Non-Remunerated Ethos (No Blood Selling)
            </h2>
            <p>
              BloodLife operates strictly on the principles of voluntary, altruistic blood donation established by the World Health Organization (WHO) and National Blood Transfusion Councils. <strong>Under no circumstances may blood, blood components, or donor participation be bought, sold, or traded for monetary remuneration or commercial consideration.</strong> Any attempt to solicit financial compensation will result in immediate and permanent account termination.
            </p>
          </section>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <AlertCircle size={16} className="text-red-600" />
              2. Platform Scope & Clinical Medical Disclaimer
            </h2>
            <p>
              BloodLife is a humanitarian communication platform designed to coordinate notifications between voluntary donors and individuals in emergency need. <strong>BloodLife is not a licensed hospital, clinical laboratory, or medical practitioner.</strong>
            </p>
            <ul className="list-disc pl-5 space-y-1.5 text-slate-600">
              <li>Final donor eligibility, clinical screening, hemoglobin evaluation, and phlebotomy must always be performed in person by qualified medical staff at a recognized hospital or certified blood bank.</li>
              <li>The WBC Health Intelligence dashboard is an educational self-tracking tool and does not provide clinical diagnosis, medical staging, or treatment plans.</li>
            </ul>
          </section>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <HeartHandshake size={16} className="text-red-600" />
              3. Clinical Deferral & Donor Health Protection
            </h2>
            <p>
              To protect donor vitality and prevent iron deficiency anemia, whole blood donations require a mandatory post-donation clinical deferral interval (standard 90 days). During this deferral window, donor availability is automatically paused to ensure complete red blood cell replenishment.
            </p>
          </section>

          <section className="space-y-3 text-xs leading-6 text-slate-600">
            <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
              <Award size={16} className="text-red-600" />
              4. Digital Verification E-Certificates
            </h2>
            <p>
              BloodLife E-Certificates are issued for humanitarian recognition and civic verification of voluntary participation. They are distinct from official hospital clinical diagnostic laboratory records and are recognized as community achievement credentials.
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
