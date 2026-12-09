import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Droplets, Menu, X } from 'lucide-react'

interface PublicNavbarProps {
  onSectionNavigate: (sectionId: string) => void
}

const publicLinks = [
  { label: 'Home', section: 'home' },
  { label: 'About Us', section: 'about' },
  { label: 'Find Blood', section: 'features' },
  { label: 'How It Works', section: 'how-it-works' },
  { label: 'Contact', section: 'contact' },
]

export default function PublicNavbar({ onSectionNavigate }: PublicNavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false)

  const navigateToSection = (sectionId: string) => {
    onSectionNavigate(sectionId)
    setMobileOpen(false)
  }

  return (
    <header className="sticky top-0 z-50 border-b border-slate-200 bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex min-h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
        <Link
          to="/"
          className="flex shrink-0 items-center gap-2.5"
          aria-label="BloodLife home"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-white shadow-sm shadow-red-200">
            <Droplets size={23} />
          </span>
          <span className="text-xl font-extrabold tracking-tight text-slate-900">
            Blood<span className="text-red-600">Life</span>
          </span>
        </Link>

        <nav aria-label="Public navigation" className="hidden items-center gap-5 xl:flex">
          {publicLinks.map((item) => (
            <a
              key={item.section}
              href={`#${item.section}`}
              onClick={(event) => {
                event.preventDefault()
                navigateToSection(item.section)
              }}
              className="whitespace-nowrap text-sm font-medium text-slate-600 transition hover:text-red-600"
            >
              {item.label}
            </a>
          ))}
          <Link
            to="/login?mode=register&role=donor"
            className="whitespace-nowrap text-sm font-semibold text-slate-700 transition hover:text-red-600"
          >
            Blood Donor Registration
          </Link>
        </nav>

        <div className="hidden shrink-0 items-center gap-2 xl:flex">
          <Link
            to="/login"
            className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-100"
          >
            Login
          </Link>
          <Link
            to="/login?mode=register"
            className="rounded-lg border border-slate-200 px-3 py-2 text-sm font-semibold text-slate-700 transition hover:border-red-200 hover:text-red-600"
          >
            Register
          </Link>
          <Link
            to="/login?mode=register&role=requester"
            className="rounded-lg bg-red-600 px-4 py-2.5 text-sm font-bold text-white shadow-sm shadow-red-200 transition hover:bg-red-700"
          >
            Request Blood
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((open) => !open)}
          className="inline-flex min-h-11 min-w-11 items-center justify-center rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 xl:hidden"
          aria-label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={mobileOpen}
        >
          {mobileOpen ? <X size={21} /> : <Menu size={21} />}
        </button>
      </div>

      {mobileOpen && (
        <nav
          aria-label="Mobile public navigation"
          className="border-t border-slate-200 bg-white px-4 py-3 shadow-lg xl:hidden"
        >
          <div className="mx-auto flex max-w-7xl flex-col gap-1">
            {publicLinks.map((item) => (
              <a
                key={item.section}
                href={`#${item.section}`}
                onClick={(event) => {
                  event.preventDefault()
                  navigateToSection(item.section)
                }}
                className="flex min-h-11 items-center rounded-lg px-3 text-sm font-medium text-slate-700 hover:bg-red-50 hover:text-red-700"
              >
                {item.label}
              </a>
            ))}
            <Link
              to="/login?mode=register&role=donor"
              onClick={() => setMobileOpen(false)}
              className="flex min-h-11 items-center rounded-lg px-3 text-sm font-semibold text-slate-700 hover:bg-red-50 hover:text-red-700"
            >
              Blood Donor Registration
            </Link>
            <div className="mt-2 grid grid-cols-2 gap-2 border-t border-slate-100 pt-3">
              <Link
                to="/login"
                onClick={() => setMobileOpen(false)}
                className="flex min-h-11 items-center justify-center rounded-lg border border-slate-200 text-sm font-semibold text-slate-700"
              >
                Login
              </Link>
              <Link
                to="/login?mode=register"
                onClick={() => setMobileOpen(false)}
                className="flex min-h-11 items-center justify-center rounded-lg border border-slate-200 text-sm font-semibold text-slate-700"
              >
                Register
              </Link>
            </div>
            <Link
              to="/login?mode=register&role=requester"
              onClick={() => setMobileOpen(false)}
              className="mt-2 flex min-h-12 items-center justify-center rounded-lg bg-red-600 px-4 text-sm font-bold text-white hover:bg-red-700"
            >
              Request Blood
            </Link>
          </div>
        </nav>
      )}
    </header>
  )
}
