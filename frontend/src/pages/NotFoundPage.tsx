import { Link } from 'react-router-dom'
import { Droplets, Home, ArrowLeft, Search } from 'lucide-react'

export default function NotFoundPage() {
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col justify-between text-slate-800">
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
                Community Blood Network
              </p>
            </div>
          </Link>

          <Link
            to="/dashboard"
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            <Home size={14} />
            Go to Dashboard
          </Link>
        </div>
      </header>

      {/* CONTENT */}
      <main className="flex-1 flex items-center justify-center p-4">
        <div className="w-full max-w-md rounded-3xl border border-slate-100 bg-white p-8 text-center shadow-lg sm:p-10">
          <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-red-50 text-red-600">
            <Search size={38} />
          </div>

          <span className="mt-6 inline-block rounded-full bg-red-100 px-3 py-1 text-xs font-extrabold text-red-700">
            ERROR 404
          </span>

          <h1 className="mt-3 text-2xl font-extrabold text-slate-900">
            Page Not Found
          </h1>

          <p className="mt-2 text-xs leading-6 text-slate-500">
            The page you are looking for doesn't exist, may have been relocated, or is temporarily unavailable.
          </p>

          <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-3">
            <Link
              to="/dashboard"
              className="inline-flex w-full sm:w-auto items-center justify-center gap-2 rounded-xl bg-red-600 px-5 py-2.5 text-xs font-bold text-white shadow-sm hover:bg-red-700"
            >
              <Home size={15} />
              Open Dashboard
            </Link>

            <Link
              to="/"
              className="inline-flex w-full sm:w-auto items-center justify-center gap-2 rounded-xl border border-slate-200 px-5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <ArrowLeft size={15} />
              Home Page
            </Link>
          </div>
        </div>
      </main>

      {/* FOOTER */}
      <footer className="border-t border-slate-200 bg-white py-5 text-center text-xs text-slate-400">
        © {new Date().getFullYear()} BloodLife Humanitarian Platform · Every Drop Counts
      </footer>
    </div>
  )
}
