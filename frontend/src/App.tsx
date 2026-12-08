
import { useState } from 'react'
import {
  Routes,
  Route,
  Link,
  useNavigate,
} from 'react-router-dom'

import {
  ArrowRight,
  Activity,
  Heart,
  HeartHandshake,
  MapPin,
  ShieldCheck,
  Users,
  Droplets,
  Menu,
  X,
  Clock,
  CheckCircle,
  HandHeart,
  Bell,
} from 'lucide-react'

import AuthPage from './pages/AuthPage'
import DashboardPage from './pages/DashboardPage'
import PublicCertificatePage from './pages/PublicCertificatePage'
import NotFoundPage from './pages/NotFoundPage'
import PrivacyPolicyPage from './pages/PrivacyPolicyPage'
import TermsPage from './pages/TermsPage'
import VerifyEmailPage from './pages/VerifyEmailPage'
import ErrorBoundary from './components/ErrorBoundary'

// --------------------------------------------------
// HOME PAGE
// --------------------------------------------------

function HomePage() {
  const navigate = useNavigate()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const scrollToSection = (id: string) => {
    document.getElementById(id)?.scrollIntoView({
      behavior: 'smooth',
    })
    setMobileMenuOpen(false)
  }

  const openRegister = () => {
    navigate('/login?mode=register')
    setMobileMenuOpen(false)
  }

  const openLogin = () => {
    navigate('/login')
    setMobileMenuOpen(false)
  }

  const bloodGroups = [
    { group: 'A+', compatibility: 'A+, AB+' },
    { group: 'A-', compatibility: 'A+, A-, AB+, AB-' },
    { group: 'B+', compatibility: 'B+, AB+' },
    { group: 'B-', compatibility: 'B+, B-, AB+, AB-' },
    { group: 'AB+', compatibility: 'AB+' },
    { group: 'AB-', compatibility: 'AB+, AB-' },
    { group: 'O+', compatibility: 'O+, A+, B+, AB+' },
    { group: 'O-', compatibility: 'All blood groups' },
  ]

  const features = [
    {
      icon: <MapPin size={25} />,
      title: 'Location-Based Donor Search',
      description:
        'Discover registered donors in your area using location-based search.',
    },
    {
      icon: <Activity size={25} />,
      title: 'Smart Blood Matching',
      description:
        'Find potential donors using blood group compatibility and distance.',
    },
    {
      icon: <Bell size={25} />,
      title: 'Emergency Notifications',
      description:
        'Notify eligible registered donors when an emergency request is created.',
    },
    {
      icon: <ShieldCheck size={25} />,
      title: 'Secure User Accounts',
      description:
        'Dedicated accounts for donors and blood requesters with secure authentication.',
    },
    {
      icon: <Users size={25} />,
      title: 'Donor Community',
      description:
        'Build a connected community of voluntary blood donors and requesters.',
    },
    {
      icon: <Clock size={25} />,
      title: 'Availability Management',
      description:
        'Donors can manage their availability and choose when they can be contacted.',
    },
  ]

  const steps = [
    {
      number: '01',
      title: 'Create an Account',
      description:
        'Register as a donor or as someone who needs blood.',
    },
    {
      number: '02',
      title: 'Share Your Details',
      description:
        'Provide your blood group and relevant location information.',
    },
    {
      number: '03',
      title: 'Find a Match',
      description:
        'Search for potential donors based on compatibility and location.',
    },
    {
      number: '04',
      title: 'Connect and Help',
      description:
        'Contact potential donors and coordinate through appropriate medical services.',
    },
  ]

  return (
    <div className="min-h-screen bg-white text-slate-800">

      {/* NAVBAR */}

      <header className="sticky top-0 z-50 border-b border-slate-100 bg-white/95 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 lg:px-8">

          <button
            onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
            className="flex items-center gap-2"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-white">
              <Droplets size={25} />
            </div>

            <span className="text-2xl font-extrabold tracking-tight text-slate-900">
              Blood<span className="text-red-600">Life</span>
            </span>
          </button>

          <nav className="hidden items-center gap-8 md:flex">
            <button
              onClick={() => scrollToSection('home')}
              className="text-sm font-medium text-slate-600 transition hover:text-red-600"
            >
              Home
            </button>

            <button
              onClick={() => scrollToSection('about')}
              className="text-sm font-medium text-slate-600 transition hover:text-red-600"
            >
              About
            </button>

            <button
              onClick={() => scrollToSection('how-it-works')}
              className="text-sm font-medium text-slate-600 transition hover:text-red-600"
            >
              How It Works
            </button>

            <button
              onClick={() => scrollToSection('features')}
              className="text-sm font-medium text-slate-600 transition hover:text-red-600"
            >
              Features
            </button>
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            <button
              onClick={openLogin}
              className="rounded-lg px-5 py-2.5 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
            >
              Log In
            </button>

            <button
              onClick={openRegister}
              className="rounded-lg bg-red-600 px-5 py-2.5 text-sm font-semibold text-white shadow-md shadow-red-100 transition hover:bg-red-700"
            >
              Join BloodLife
            </button>
          </div>

          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="rounded-lg p-2 text-slate-700 md:hidden"
            aria-label="Toggle navigation"
          >
            {mobileMenuOpen ? <X size={25} /> : <Menu size={25} />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="border-t border-slate-100 bg-white px-5 py-5 md:hidden">
            <div className="flex flex-col gap-4">
              <button onClick={() => scrollToSection('home')} className="text-left font-medium">
                Home
              </button>
              <button onClick={() => scrollToSection('about')} className="text-left font-medium">
                About
              </button>
              <button onClick={() => scrollToSection('how-it-works')} className="text-left font-medium">
                How It Works
              </button>
              <button onClick={() => scrollToSection('features')} className="text-left font-medium">
                Features
              </button>

              <button
                onClick={openLogin}
                className="rounded-lg border border-slate-200 py-3 font-semibold"
              >
                Log In
              </button>

              <button
                onClick={openRegister}
                className="rounded-lg bg-red-600 py-3 font-semibold text-white"
              >
                Join BloodLife
              </button>
            </div>
          </div>
        )}
      </header>

      {/* HERO */}

      <main>
        <section
          id="home"
          className="relative overflow-hidden bg-gradient-to-br from-red-50 via-white to-rose-50"
        >
          <div className="mx-auto grid max-w-7xl items-center gap-12 px-5 py-20 lg:grid-cols-2 lg:px-8 lg:py-28">

            <div>
              <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-red-100 bg-white px-4 py-2 text-sm font-semibold text-red-600 shadow-sm">
                <Heart size={16} />
                Every Drop Can Make a Difference
              </div>

              <h1 className="max-w-2xl text-5xl font-extrabold leading-tight tracking-tight text-slate-900 md:text-6xl">
                Built to Connect.
                <span className="block text-red-600">
                  Designed to Help.
                </span>
              </h1>

              <p className="mt-6 max-w-xl text-lg leading-8 text-slate-600">
                BloodLife brings voluntary blood donors and people in need
                closer together through a connected community and intelligent
                donor discovery.
              </p>

              <div className="mt-9 flex flex-col gap-4 sm:flex-row">
                <button
                  onClick={openRegister}
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-red-600 px-7 py-4 font-semibold text-white shadow-lg shadow-red-200 transition hover:-translate-y-1 hover:bg-red-700"
                >
                  Become a Donor
                  <ArrowRight size={19} />
                </button>

                <button
                  onClick={openRegister}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-7 py-4 font-semibold text-slate-700 transition hover:border-red-200 hover:text-red-600"
                >
                  Request Blood
                  <HeartHandshake size={19} />
                </button>
              </div>

              <div className="mt-10 flex flex-wrap gap-6 text-sm text-slate-500">
                <div className="flex items-center gap-2">
                  <ShieldCheck size={18} className="text-green-600" />
                  Secure Accounts
                </div>
                <div className="flex items-center gap-2">
                  <MapPin size={18} className="text-red-600" />
                  Location-Based Search
                </div>
              </div>
            </div>

            <div className="relative mx-auto w-full max-w-lg">
              <div className="absolute -left-8 top-12 h-36 w-36 rounded-full bg-red-200/50 blur-3xl" />
              <div className="absolute -right-8 bottom-8 h-40 w-40 rounded-full bg-rose-200/60 blur-3xl" />

              <div className="relative rounded-3xl border border-white bg-white p-7 shadow-2xl shadow-red-100/70">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-slate-500">
                      BloodLife
                    </p>
                    <h2 className="mt-1 text-xl font-bold text-slate-900">
                      Blood Group Matching
                    </h2>
                  </div>

                  <div className="rounded-xl bg-red-50 p-3 text-red-600">
                    <Droplets size={26} />
                  </div>
                </div>

                <div className="mt-8 grid grid-cols-4 gap-3">
                  {bloodGroups.map((item) => (
                    <div
                      key={item.group}
                      title={`Compatible recipients: ${item.compatibility}`}
                      className="flex aspect-square flex-col items-center justify-center rounded-2xl border border-red-100 bg-red-50/70 transition hover:-translate-y-1 hover:bg-red-100"
                    >
                      <span className="text-2xl font-extrabold text-red-600">
                        {item.group}
                      </span>
                      <span className="mt-1 text-xs text-slate-500">
                        Blood
                      </span>
                    </div>
                  ))}
                </div>

                <div className="mt-7 rounded-2xl bg-slate-50 p-5">
                  <div className="flex items-center gap-3">
                    <div className="rounded-xl bg-green-100 p-2 text-green-700">
                      <CheckCircle size={22} />
                    </div>
                    <div>
                      <p className="font-bold text-slate-800">
                        Smart Donor Discovery
                      </p>
                      <p className="mt-1 text-sm text-slate-500">
                        Compatibility and location-based matching
                      </p>
                    </div>
                  </div>
                </div>

                <p className="mt-4 text-center text-xs text-slate-400">
                  Illustrative compatibility information. Final transfusion
                  decisions must be made by qualified medical professionals.
                </p>
              </div>
            </div>

          </div>
        </section>

        {/* ABOUT */}

        <section id="about" className="scroll-mt-24 py-24">
          <div className="mx-auto max-w-7xl px-5 lg:px-8">
            <div className="mx-auto max-w-3xl text-center">
              <span className="text-sm font-bold uppercase tracking-widest text-red-600">
                About BloodLife
              </span>

              <h2 className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 md:text-4xl">
                Connecting People Through the Power of Giving
              </h2>

              <p className="mt-6 text-lg leading-8 text-slate-600">
                Finding a suitable blood donor at the right time can be
                challenging. BloodLife aims to simplify donor discovery by
                bringing donors and requesters onto one accessible platform.
              </p>
            </div>

            <div className="mt-16 grid gap-7 md:grid-cols-3">
              <div className="rounded-2xl border border-slate-100 bg-white p-8 shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
                <div className="mb-5 inline-flex rounded-xl bg-red-50 p-3 text-red-600">
                  <Heart size={27} />
                </div>
                <h3 className="text-xl font-bold text-slate-900">
                  Our Mission
                </h3>
                <p className="mt-3 leading-7 text-slate-600">
                  Make voluntary blood donation more accessible through
                  technology and community participation.
                </p>
              </div>

              <div className="rounded-2xl border border-slate-100 bg-white p-8 shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
                <div className="mb-5 inline-flex rounded-xl bg-blue-50 p-3 text-blue-600">
                  <Users size={27} />
                </div>
                <h3 className="text-xl font-bold text-slate-900">
                  Our Community
                </h3>
                <p className="mt-3 leading-7 text-slate-600">
                  Bring donors, requesters and communities together to
                  encourage responsible blood donation.
                </p>
              </div>

              <div className="rounded-2xl border border-slate-100 bg-white p-8 shadow-sm transition hover:-translate-y-1 hover:shadow-lg">
                <div className="mb-5 inline-flex rounded-xl bg-green-50 p-3 text-green-600">
                  <Activity size={27} />
                </div>
                <h3 className="text-xl font-bold text-slate-900">
                  Our Vision
                </h3>
                <p className="mt-3 leading-7 text-slate-600">
                  Support stronger healthcare communities through better
                  access to voluntary donor information.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* HOW IT WORKS */}

        <section id="how-it-works" className="scroll-mt-24 bg-slate-50 py-24">
          <div className="mx-auto max-w-7xl px-5 lg:px-8">
            <div className="text-center">
              <span className="text-sm font-bold uppercase tracking-widest text-red-600">
                Simple Process
              </span>

              <h2 className="mt-4 text-3xl font-extrabold text-slate-900 md:text-4xl">
                How BloodLife Works
              </h2>

              <p className="mx-auto mt-4 max-w-2xl text-slate-600">
                A simple process designed to help donors and requesters
                connect more efficiently.
              </p>
            </div>

            <div className="mt-16 grid gap-8 md:grid-cols-4">
              {steps.map((step, index) => (
                <div key={step.number} className="relative">
                  <div className="rounded-2xl border border-slate-100 bg-white p-7 shadow-sm">
                    <span className="text-4xl font-extrabold text-red-100">
                      {step.number}
                    </span>

                    <h3 className="mt-5 text-xl font-bold text-slate-900">
                      {step.title}
                    </h3>

                    <p className="mt-3 leading-7 text-slate-600">
                      {step.description}
                    </p>
                  </div>

                  {index !== steps.length - 1 && (
                    <div className="absolute -right-5 top-1/2 hidden -translate-y-1/2 text-red-300 md:block">
                      <ArrowRight size={24} />
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* FEATURES */}

        <section id="features" className="scroll-mt-24 py-24">
          <div className="mx-auto max-w-7xl px-5 lg:px-8">
            <div className="text-center">
              <span className="text-sm font-bold uppercase tracking-widest text-red-600">
                Platform Features
              </span>

              <h2 className="mt-4 text-3xl font-extrabold text-slate-900 md:text-4xl">
                Technology With a Purpose
              </h2>

              <p className="mx-auto mt-4 max-w-2xl text-slate-600">
                Useful tools designed to support a connected and responsible
                blood donor community.
              </p>
            </div>

            <div className="mt-14 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {features.map((feature) => (
                <div
                  key={feature.title}
                  className="group rounded-2xl border border-slate-100 bg-white p-7 transition hover:-translate-y-1 hover:border-red-100 hover:shadow-xl hover:shadow-red-50"
                >
                  <div className="mb-5 inline-flex rounded-xl bg-red-50 p-3 text-red-600 transition group-hover:bg-red-600 group-hover:text-white">
                    {feature.icon}
                  </div>

                  <h3 className="text-lg font-bold text-slate-900">
                    {feature.title}
                  </h3>

                  <p className="mt-3 leading-7 text-slate-600">
                    {feature.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* JOIN CTA */}

        <section id="join" className="scroll-mt-24 px-5 pb-24 lg:px-8">
          <div className="mx-auto max-w-7xl overflow-hidden rounded-3xl bg-red-600 px-7 py-16 text-center text-white md:px-16">
            <div className="mx-auto max-w-3xl">
              <div className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-white/15">
                <HandHeart size={35} />
              </div>

              <h2 className="mt-7 text-3xl font-extrabold md:text-4xl">
                Be Someone's Reason to Hope
              </h2>

              <p className="mt-5 text-lg leading-8 text-red-100">
                Join the BloodLife community. Register as a voluntary donor
                or create an account to submit a blood request.
              </p>

              <button
                onClick={openRegister}
                className="mt-8 inline-flex items-center gap-2 rounded-xl bg-white px-8 py-4 font-bold text-red-600 transition hover:-translate-y-1 hover:bg-red-50"
              >
                Get Started
                <ArrowRight size={19} />
              </button>
            </div>
          </div>
        </section>
      </main>

      {/* FOOTER */}

      <footer className="border-t border-slate-100 bg-slate-50">
        <div className="mx-auto max-w-7xl px-5 py-12 lg:px-8">
          <div className="grid gap-10 md:grid-cols-2">
            <div>
              <div className="flex items-center gap-2">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-white">
                  <Droplets size={24} />
                </div>
                <span className="text-2xl font-extrabold text-slate-900">
                  Blood<span className="text-red-600">Life</span>
                </span>
              </div>

              <p className="mt-4 max-w-md leading-7 text-slate-500">
                A community-focused platform designed to connect voluntary
                blood donors and people seeking blood.
              </p>
            </div>

            <div className="md:text-right">
              <h3 className="font-bold text-slate-900">
                Quick Links
              </h3>

              <div className="mt-4 flex flex-wrap gap-5 md:justify-end">
                <button onClick={() => scrollToSection('about')} className="text-sm text-slate-500 hover:text-red-600">
                  About
                </button>
                <button onClick={() => scrollToSection('features')} className="text-sm text-slate-500 hover:text-red-600">
                  Features
                </button>
                <Link to="/privacy" className="text-sm text-slate-500 hover:text-red-600">
                  Privacy Policy
                </Link>
                <Link to="/terms" className="text-sm text-slate-500 hover:text-red-600">
                  Terms of Service
                </Link>
                <button onClick={openLogin} className="text-sm text-slate-500 hover:text-red-600">
                  Log In
                </button>
                <button onClick={openRegister} className="text-sm text-slate-500 hover:text-red-600">
                  Register
                </button>
              </div>
            </div>
          </div>

          <div className="mt-10 border-t border-slate-200 pt-6 text-center text-sm text-slate-400">
            © {new Date().getFullYear()} BloodLife. Built to connect. Designed to help.
          </div>
        </div>
      </footer>
    </div>
  )
}

// --------------------------------------------------
// APP ROUTES
// --------------------------------------------------

function App() {
  return (
    <ErrorBoundary>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<AuthPage />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/donor" element={<DashboardPage />} />
        <Route path="/verify-certificate/:code" element={<PublicCertificatePage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="/privacy" element={<PrivacyPolicyPage />} />
        <Route path="/terms" element={<TermsPage />} />
        <Route path="/not-found" element={<NotFoundPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </ErrorBoundary>
  )
}

export default App
