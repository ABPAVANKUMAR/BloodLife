import { useState } from 'react'
import {
  X,
  HeartPulse,
  ShieldCheck,
  MapPin,
  Award,
  ArrowRight,
  ArrowLeft,
  CheckCircle2,
  Droplets,
} from 'lucide-react'

interface OnboardingModalProps {
  isOpen: boolean
  onClose: () => void
  userRole: string
}

export default function OnboardingModal({
  isOpen,
  onClose,
  userRole,
}: OnboardingModalProps) {
  const [step, setStep] = useState(1)
  const isDonor = userRole === 'donor'

  if (!isOpen) return null

  const handleFinish = () => {
    localStorage.setItem('bloodlife_onboarded', 'true')
    onClose()
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs">
      <div className="w-full max-w-lg rounded-3xl bg-white p-6 sm:p-8 shadow-2xl space-y-6">
        {/* HEADER */}
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-red-600 text-white">
              <Droplets size={20} />
            </div>
            <div>
              <h2 className="text-sm font-extrabold text-slate-900">
                Welcome to BloodLife
              </h2>
              <p className="text-[11px] text-slate-400">
                Step {step} of 3 · Quick Guided Tour
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleFinish}
            className="rounded-xl p-2 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X size={18} />
          </button>
        </div>

        {/* STEP CONTENT */}
        <div className="py-2">
          {step === 1 && (
            <div className="space-y-4 text-center sm:text-left">
              <div className="mx-auto sm:mx-0 flex h-14 w-14 items-center justify-center rounded-2xl bg-red-50 text-red-600">
                <HeartPulse size={30} />
              </div>
              <h3 className="text-xl font-bold text-slate-900">
                Community-Powered Voluntary Blood Network
              </h3>
              <p className="text-xs leading-6 text-slate-600">
                BloodLife was created to bridge the critical gap between voluntary blood donors and families facing medical emergencies. Every request broadcast through BloodLife is matched using Rh/ABO compatibility and geographical distance.
              </p>
              <div className="rounded-2xl border border-red-100 bg-red-50/50 p-3.5 text-xs text-red-800">
                <strong>Our Sacred Promise:</strong> BloodLife is strictly non-commercial. Blood donation is voluntary, altruistic, and life-saving.
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4 text-center sm:text-left">
              <div className="mx-auto sm:mx-0 flex h-14 w-14 items-center justify-center rounded-2xl bg-emerald-50 text-emerald-600">
                {isDonor ? <Award size={30} /> : <MapPin size={30} />}
              </div>
              <h3 className="text-xl font-bold text-slate-900">
                {isDonor ? 'How Blood Donation Works for Donors' : 'How Emergency Requests Work'}
              </h3>
              {isDonor ? (
                <ul className="space-y-2.5 text-xs text-slate-600">
                  <li className="flex items-start gap-2">
                    <CheckCircle2 size={16} className="text-emerald-600 shrink-0 mt-0.5" />
                    <span><strong>Match Notifications:</strong> You receive real-time notifications whenever an emergency blood requirement in your city matches your blood group.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <CheckCircle2 size={16} className="text-emerald-600 shrink-0 mt-0.5" />
                    <span><strong>Report & Verify:</strong> Once you donate at the hospital, report your details to earn an official verified Digital E-Certificate.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <CheckCircle2 size={16} className="text-emerald-600 shrink-0 mt-0.5" />
                    <span><strong>Clinical Deferral:</strong> After whole blood donation, a 90-day clinical recovery deferral safeguards your body while red blood cells replenish.</span>
                  </li>
                </ul>
              ) : (
                <ul className="space-y-2.5 text-xs text-slate-600">
                  <li className="flex items-start gap-2">
                    <CheckCircle2 size={16} className="text-emerald-600 shrink-0 mt-0.5" />
                    <span><strong>Emergency Broadcast:</strong> Submit required blood group, hospital location, and units needed to notify compatible nearby donors.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <CheckCircle2 size={16} className="text-emerald-600 shrink-0 mt-0.5" />
                    <span><strong>Progress Tracking:</strong> Track donors who accept, review submitted donation proofs, and confirm fulfilled units in real time.</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <CheckCircle2 size={16} className="text-emerald-600 shrink-0 mt-0.5" />
                    <span><strong>Nearby Blood Banks:</strong> Locate certified government and regional blood bank centers with interactive map navigation.</span>
                  </li>
                </ul>
              )}
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4 text-center sm:text-left">
              <div className="mx-auto sm:mx-0 flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
                <ShieldCheck size={30} />
              </div>
              <h3 className="text-xl font-bold text-slate-900">
                Your Privacy is Completely Protected
              </h3>
              <p className="text-xs leading-6 text-slate-600">
                BloodLife guarantees that donor telephone numbers and exact residential street coordinates are never published on discovery maps or exposed on public verification certificates.
              </p>
              <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600 space-y-1">
                <p className="font-bold text-slate-800">You remain in total control:</p>
                <p>You can toggle your availability or discovery consent anytime, and delete your profile or account at will from the Account Settings menu.</p>
              </div>
            </div>
          )}
        </div>

        {/* STEP PROGRESS DOTS */}
        <div className="flex items-center justify-center gap-2 pt-2">
          {[1, 2, 3].map((s) => (
            <div
              key={s}
              className={`h-2 rounded-full transition-all ${
                s === step ? 'w-6 bg-red-600' : 'w-2 bg-slate-200'
              }`}
            />
          ))}
        </div>

        {/* FOOTER ACTIONS */}
        <div className="flex items-center justify-between border-t border-slate-100 pt-4">
          {step > 1 ? (
            <button
              type="button"
              onClick={() => setStep(step - 1)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              <ArrowLeft size={14} />
              Previous
            </button>
          ) : (
            <button
              type="button"
              onClick={handleFinish}
              className="text-xs font-semibold text-slate-400 hover:text-slate-600"
            >
              Skip Tour
            </button>
          )}

          {step < 3 ? (
            <button
              type="button"
              onClick={() => setStep(step + 1)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-5 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-red-700"
            >
              Next Step
              <ArrowRight size={14} />
            </button>
          ) : (
            <button
              type="button"
              onClick={handleFinish}
              className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-6 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-red-700"
            >
              Get Started
              <CheckCircle2 size={14} />
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
