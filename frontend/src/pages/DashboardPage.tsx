
import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity,
  Bell,
  Droplets,
  HeartHandshake,
  LogOut,
  MapPin,
  RefreshCw,
  ShieldCheck,
  UserRound,
  Save,
  Phone,
} from 'lucide-react'

import {
  getCurrentUser,
  logoutUser,
  type User,
} from '../services/auth'

import {
  getDonorProfile,
  createDonorProfile,
  updateDonorProfile,
  updateDonorAvailability,
  getMyRequests,
  getUnreadCount,
  createBloodRequest,
  type DonorProfile,
  type DonorProfileInput,
  type BloodRequest,
  type BloodGroup,
  type BloodRequestInput,
  type RequestUrgency,
} from '../services/dashboard'

function DashboardPage() {
  const navigate = useNavigate()

  const [user, setUser] = useState<User | null>(null)
  const [donorProfile, setDonorProfile] = useState<DonorProfile | null>(null)
  const [requests, setRequests] = useState<BloodRequest[]>([])
  const [unreadCount, setUnreadCount] = useState(0)

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [requestSaving, setRequestSaving] = useState(false)

  const [error, setError] = useState('')
  const [profileMessage, setProfileMessage] = useState('')
  const [requestMessage, setRequestMessage] = useState('')

  const [form, setForm] = useState<DonorProfileInput>({
    blood_group: 'O+',
    phone: '',
    city: '',
    locality: '',
    last_donation_date: null,
    discovery_consent: false,
  })

  const [requestForm, setRequestForm] = useState<BloodRequestInput>({
    blood_group: 'O+',
    units_required: 1,
    hospital_name: '',
    city: '',
    locality: '',
    urgency: 'normal',
    notes: '',
  })

  const isDonor = user?.role === 'donor'

  const loadDashboard = async () => {
    setLoading(true)
    setError('')

    try {
      const currentUser = await getCurrentUser()
      setUser(currentUser)

      const [requestResult, notificationResult] = await Promise.all([
        getMyRequests(),
        getUnreadCount(),
      ])

      setRequests(requestResult)
      setUnreadCount(notificationResult.unread_count)

      if (currentUser.role === 'donor') {
        try {
          const profile = await getDonorProfile()
          setDonorProfile(profile)

          setForm({
            blood_group: profile.blood_group,
            phone: profile.phone || '',
            city: profile.city,
            locality: profile.locality || '',
            last_donation_date: profile.last_donation_date,
            discovery_consent: profile.discovery_consent,
          })
        } catch {
          setDonorProfile(null)
        }
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : ''

      if (
        message.includes('401') ||
        message.toLowerCase().includes('unauthorized')
      ) {
        logoutUser()
        navigate('/login')
        return
      }

      setError(
        'Unable to load your dashboard. Please check that the backend is running.',
      )
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void loadDashboard()
  }, [])

  const handleLogout = () => {
    logoutUser()
    navigate('/login')
  }

  // SAVE DONOR PROFILE
  const handleProfileSubmit = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault()
    setSaving(true)
    setProfileMessage('')

    try {
      const profileData: DonorProfileInput = {
        ...form,
        phone: form.phone?.trim() || null,
        city: form.city.trim(),
        locality: form.locality?.trim() || null,
        last_donation_date: form.last_donation_date || null,
      }

      const savedProfile = donorProfile
        ? await updateDonorProfile(profileData)
        : await createDonorProfile(profileData)

      setDonorProfile(savedProfile)

      setForm({
        blood_group: savedProfile.blood_group,
        phone: savedProfile.phone || '',
        city: savedProfile.city,
        locality: savedProfile.locality || '',
        last_donation_date: savedProfile.last_donation_date,
        discovery_consent: savedProfile.discovery_consent,
      })

      setProfileMessage('Your donor profile has been saved successfully.')
    } catch (err: any) {
      const detail = err?.response?.data?.detail

      setProfileMessage(
        typeof detail === 'string'
          ? detail
          : 'Unable to save your profile. Please check your details and try again.',
      )
    } finally {
      setSaving(false)
    }
  }

  // UPDATE DONOR AVAILABILITY
  const handleAvailability = async () => {
    if (!donorProfile) return

    try {
      const updatedProfile = await updateDonorAvailability(
        !donorProfile.is_available,
      )

      setDonorProfile(updatedProfile)
      setProfileMessage('Your availability has been updated.')
    } catch {
      setProfileMessage('Unable to update availability. Please try again.')
    }
  }

  // SUBMIT REQUESTER BLOOD REQUEST
  const handleRequestSubmit = async (
    event: React.FormEvent<HTMLFormElement>,
  ) => {
    event.preventDefault()
    setRequestSaving(true)
    setRequestMessage('')

    try {
      const savedRequest = await createBloodRequest({
        ...requestForm,
        hospital_name: requestForm.hospital_name.trim(),
        city: requestForm.city.trim(),
        locality: requestForm.locality?.trim() || null,
        notes: requestForm.notes?.trim() || null,
      })

      setRequests((previous) => [savedRequest, ...previous])

      setRequestForm({
        blood_group: 'O+',
        units_required: 1,
        hospital_name: '',
        city: '',
        locality: '',
        urgency: 'normal',
        notes: '',
      })

      setRequestMessage(
        `Blood request #${savedRequest.id} submitted successfully!`,
      )
    } catch (err: any) {
      const detail = err?.response?.data?.detail

      setRequestMessage(
        typeof detail === 'string'
          ? detail
          : 'Unable to submit your request. Please check your details and try again.',
      )
    } finally {
      setRequestSaving(false)
    }
  }

  // LOADING SCREEN
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="text-center">
          <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-red-100 border-t-red-600" />

          <p className="mt-4 text-sm font-medium text-slate-500">
            Loading your BloodLife dashboard...
          </p>
        </div>
      </div>
    )
  }

  // ERROR SCREEN
  if (error || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 px-5">
        <div className="w-full max-w-md rounded-3xl border border-slate-100 bg-white p-8 text-center shadow-sm">
          <Activity className="mx-auto text-red-600" size={36} />

          <h1 className="mt-4 text-xl font-bold text-slate-900">
            Dashboard unavailable
          </h1>

          <p className="mt-2 text-sm text-slate-500">
            {error || 'We could not verify your account.'}
          </p>

          <button
            onClick={() => void loadDashboard()}
            className="mt-6 rounded-xl bg-red-600 px-5 py-3 font-semibold text-white"
          >
            Try again
          </button>

          <button
            onClick={handleLogout}
            className="ml-3 rounded-xl border border-slate-200 px-5 py-3 font-semibold text-slate-700"
          >
            Log out
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-slate-50">

      {/* HEADER */}
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 lg:px-8">

          <button
            onClick={() => navigate('/')}
            className="flex items-center gap-3"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-white">
              <Droplets size={23} />
            </div>

            <div className="text-left">
              <p className="text-xl font-extrabold text-slate-900">
                Blood<span className="text-red-600">Life</span>
              </p>

              <p className="text-xs text-slate-500">
                Community blood network
              </p>
            </div>
          </button>

          <div className="flex items-center gap-3">

            <div className="relative rounded-xl bg-slate-100 p-3 text-slate-600">
              <Bell size={19} />

              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-xs font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </div>

            <button
              onClick={handleLogout}
              className="flex items-center gap-2 rounded-xl border border-slate-200 px-3 py-2.5 text-sm font-semibold text-slate-600 hover:bg-red-50 hover:text-red-600"
            >
              <LogOut size={17} />
              <span className="hidden sm:inline">Log out</span>
            </button>

          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-5 py-8 lg:px-8">

        {/* WELCOME */}
        <section className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">

          <div>
            <p className="text-sm font-semibold text-red-600">
              YOUR BLOODLIFE SPACE
            </p>

            <h1 className="mt-2 text-3xl font-extrabold text-slate-900">
              Welcome, {user.full_name.split(' ')[0]}!
            </h1>

            <p className="mt-2 text-slate-500">
              {isDonor
                ? 'Your willingness to donate can make a meaningful difference.'
                : 'Create blood requests and track their progress.'}
            </p>
          </div>

          <button
            onClick={() => void loadDashboard()}
            className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm font-semibold text-slate-700"
          >
            <RefreshCw size={16} />
            Refresh dashboard
          </button>

        </section>

        {/* ACCOUNT INFORMATION */}
        <section className="mt-8 grid gap-5 md:grid-cols-3">

          <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm md:col-span-2">
            <div className="flex items-start gap-4">

              <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-red-50 text-red-600">
                <UserRound size={24} />
              </div>

              <div>
                <h2 className="font-bold text-slate-900">
                  Account information
                </h2>

                <p className="mt-1 break-all text-sm text-slate-500">
                  {user.email}
                </p>

                <div className="mt-3 flex flex-wrap gap-2">

                  <span className="rounded-full bg-red-50 px-3 py-1 text-xs font-semibold capitalize text-red-700">
                    {user.role}
                  </span>

                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
                    <ShieldCheck size={13} />
                    {user.is_active ? 'Active account' : 'Inactive account'}
                  </span>

                </div>
              </div>
            </div>
          </div>

          <div className="rounded-2xl bg-red-600 p-6 text-white">

            <div className="flex items-center justify-between">
              <p className="text-sm text-red-100">Notifications</p>
              <Bell size={21} />
            </div>

            <p className="mt-4 text-4xl font-extrabold">
              {unreadCount}
            </p>

            <p className="mt-1 text-sm text-red-100">
              Unread notifications
            </p>

          </div>

        </section>

        {/* DONOR DASHBOARD */}
        {isDonor && (
          <section className="mt-8 rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">

            <div className="flex items-center gap-3">

              <div className="rounded-xl bg-red-50 p-3 text-red-600">
                <HeartHandshake size={23} />
              </div>

              <div>
                <h2 className="text-xl font-bold text-slate-900">
                  Donor Profile
                </h2>

                <p className="text-sm text-slate-500">
                  Complete your information to participate in donor discovery.
                </p>
              </div>

            </div>

            <form
              onSubmit={handleProfileSubmit}
              className="mt-7 space-y-5"
            >

              <div className="grid gap-5 sm:grid-cols-2">

                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">
                    Mobile number
                  </label>

                  <div className="relative">
                    <Phone
                      className="absolute left-3 top-3.5 text-slate-400"
                      size={18}
                    />

                    <input
                      type="tel"
                      required
                      maxLength={15}
                      value={form.phone || ''}
                      onChange={(e) =>
                        setForm({ ...form, phone: e.target.value })
                      }
                      placeholder="Enter your mobile number"
                      className="w-full rounded-xl border border-slate-200 py-3 pl-10 pr-4 outline-none focus:border-red-500 focus:ring-2 focus:ring-red-100"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">
                    Blood group
                  </label>

                  <select
                    required
                    value={form.blood_group}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        blood_group: e.target.value as BloodGroup,
                      })
                    }
                    className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 outline-none focus:border-red-500"
                  >
                    {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map(
                      (group) => (
                        <option key={group} value={group}>
                          {group}
                        </option>
                      ),
                    )}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">
                    City
                  </label>

                  <input
                    required
                    value={form.city}
                    onChange={(e) =>
                      setForm({ ...form, city: e.target.value })
                    }
                    placeholder="e.g. Bengaluru"
                    className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">
                    Locality
                  </label>

                  <input
                    value={form.locality || ''}
                    onChange={(e) =>
                      setForm({ ...form, locality: e.target.value })
                    }
                    placeholder="e.g. Whitefield"
                    className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">
                    Last blood donation date
                  </label>

                  <input
                    type="date"
                    value={form.last_donation_date || ''}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        last_donation_date: e.target.value || null,
                      })
                    }
                    className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                  />
                </div>

              </div>

              <label className="flex items-start gap-3 rounded-xl bg-slate-50 p-4">

                <input
                  type="checkbox"
                  checked={Boolean(form.discovery_consent)}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      discovery_consent: e.target.checked,
                    })
                  }
                  className="mt-1 h-4 w-4 accent-red-600"
                />

                <span className="text-sm leading-6 text-slate-600">
                  I consent to having my donor profile included in BloodLife
                  donor searches. My contact details must only be shared
                  according to the platform's privacy and contact rules.
                </span>

              </label>

              <div className="flex flex-wrap items-center gap-4">

                <button
                  type="submit"
                  disabled={saving}
                  className="inline-flex items-center gap-2 rounded-xl bg-red-600 px-6 py-3 font-semibold text-white hover:bg-red-700 disabled:opacity-60"
                >
                  <Save size={18} />
                  {saving
                    ? 'Saving...'
                    : donorProfile
                      ? 'Update donor profile'
                      : 'Save donor profile'}
                </button>

                {donorProfile && (
                  <button
                    type="button"
                    onClick={() => void handleAvailability()}
                    className={`rounded-xl px-5 py-3 font-semibold ${
                      donorProfile.is_available
                        ? 'bg-emerald-100 text-emerald-700 hover:bg-emerald-200'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    }`}
                  >
                    {donorProfile.is_available
                      ? 'Available — turn off'
                      : 'Currently unavailable — turn on'}
                  </button>
                )}

              </div>

              {profileMessage && (
                <p className="rounded-xl bg-slate-50 p-3 text-sm text-slate-700">
                  {profileMessage}
                </p>
              )}

            </form>

            {donorProfile && (
              <div className="mt-6 grid gap-4 border-t border-slate-100 pt-5 sm:grid-cols-3">

                <div>
                  <p className="text-xs font-medium uppercase text-slate-400">
                    Profile status
                  </p>
                  <p className="mt-1 font-semibold text-slate-800">
                    Registered
                  </p>
                </div>

                <div>
                  <p className="text-xs font-medium uppercase text-slate-400">
                    Blood group
                  </p>
                  <p className="mt-1 text-lg font-bold text-red-600">
                    {donorProfile.blood_group}
                  </p>
                </div>

                <div>
                  <p className="text-xs font-medium uppercase text-slate-400">
                    Availability
                  </p>
                  <p
                    className={`mt-1 font-semibold ${
                      donorProfile.is_available
                        ? 'text-emerald-600'
                        : 'text-slate-500'
                    }`}
                  >
                    {donorProfile.is_available
                      ? 'Available'
                      : 'Not available'}
                  </p>
                </div>

              </div>
            )}

          </section>
        )}

        {/* REQUESTER DASHBOARD */}
        {!isDonor && (
          <div className="mt-8 space-y-8">

            {/* CREATE BLOOD REQUEST */}
            <section className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">

              <div className="flex items-center gap-3">

                <div className="rounded-xl bg-red-50 p-3 text-red-600">
                  <Droplets size={24} />
                </div>

                <div>
                  <h2 className="text-xl font-bold text-slate-900">
                    Request Blood
                  </h2>

                  <p className="text-sm text-slate-500">
                    Enter the blood group and details of your requirement.
                  </p>
                </div>

              </div>

              <form
                onSubmit={handleRequestSubmit}
                className="mt-7 space-y-5"
              >

                <div className="grid gap-5 sm:grid-cols-2">

                  {/* BLOOD GROUP */}
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Required blood group
                    </label>

                    <select
                      required
                      value={requestForm.blood_group}
                      onChange={(e) =>
                        setRequestForm({
                          ...requestForm,
                          blood_group: e.target.value as BloodGroup,
                        })
                      }
                      className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 outline-none focus:border-red-500"
                    >
                      {['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-'].map(
                        (group) => (
                          <option key={group} value={group}>
                            {group}
                          </option>
                        ),
                      )}
                    </select>
                  </div>

                  {/* UNITS */}
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Units required
                    </label>

                    <input
                      type="number"
                      required
                      min="1"
                      max="20"
                      value={requestForm.units_required}
                      onChange={(e) =>
                        setRequestForm({
                          ...requestForm,
                          units_required: Number(e.target.value),
                        })
                      }
                      className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                    />
                  </div>

                  {/* HOSPITAL */}
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Hospital name
                    </label>

                    <input
                      type="text"
                      required
                      value={requestForm.hospital_name}
                      onChange={(e) =>
                        setRequestForm({
                          ...requestForm,
                          hospital_name: e.target.value,
                        })
                      }
                      placeholder="Enter hospital name"
                      className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                    />
                  </div>

                  {/* CITY */}
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      City
                    </label>

                    <input
                      type="text"
                      required
                      value={requestForm.city}
                      onChange={(e) =>
                        setRequestForm({
                          ...requestForm,
                          city: e.target.value,
                        })
                      }
                      placeholder="e.g. Bengaluru"
                      className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                    />
                  </div>

                  {/* LOCALITY */}
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Locality
                    </label>

                    <input
                      type="text"
                      value={requestForm.locality || ''}
                      onChange={(e) =>
                        setRequestForm({
                          ...requestForm,
                          locality: e.target.value,
                        })
                      }
                      placeholder="e.g. Whitefield"
                      className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                    />
                  </div>

                  {/* URGENCY */}
                  <div>
                    <label className="mb-2 block text-sm font-semibold text-slate-700">
                      Urgency
                    </label>

                    <select
                      required
                      value={requestForm.urgency}
                      onChange={(e) =>
                        setRequestForm({
                          ...requestForm,
                          urgency: e.target.value as RequestUrgency,
                        })
                      }
                      className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 outline-none focus:border-red-500"
                    >
                      <option value="normal">Normal</option>
                      <option value="high">High</option>
                      <option value="critical">Critical</option>
                    </select>
                  </div>

                </div>

                {/* NOTES */}
                <div>
                  <label className="mb-2 block text-sm font-semibold text-slate-700">
                    Additional information
                  </label>

                  <textarea
                    rows={3}
                    value={requestForm.notes || ''}
                    onChange={(e) =>
                      setRequestForm({
                        ...requestForm,
                        notes: e.target.value,
                      })
                    }
                    placeholder="Optional details about the blood requirement..."
                    className="w-full rounded-xl border border-slate-200 px-4 py-3 outline-none focus:border-red-500"
                  />
                </div>

                {/* SUBMIT */}
                <button
                  type="submit"
                  disabled={requestSaving}
                  className="inline-flex items-center gap-2 rounded-xl bg-red-600 px-6 py-3 font-semibold text-white hover:bg-red-700 disabled:opacity-60"
                >
                  <Droplets size={18} />
                  {requestSaving
                    ? 'Submitting...'
                    : 'Submit Blood Request'}
                </button>

                {requestMessage && (
                  <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-700">
                    {requestMessage}
                  </p>
                )}

              </form>
            </section>

            {/* MY BLOOD REQUESTS */}
            <section className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">

              <h2 className="text-lg font-bold text-slate-900">
                My blood requests
              </h2>

              <p className="mt-1 text-sm text-slate-500">
                Track the requests submitted through your account.
              </p>

              {requests.length > 0 ? (
                <div className="mt-5 space-y-3">

                  {requests.map((request) => (
                    <div
                      key={request.id}
                      className="rounded-xl border border-slate-100 p-4"
                    >

                      <div className="flex flex-wrap items-center justify-between gap-2">

                        <p className="font-bold text-slate-900">
                          {request.blood_group} · {request.units_required} unit(s)
                        </p>

                        <span className="rounded-full bg-red-50 px-3 py-1 text-xs font-semibold capitalize text-red-700">
                          {request.urgency}
                        </span>

                      </div>

                      <p className="mt-2 text-sm text-slate-600">
                        {request.hospital_name} · {request.city}
                      </p>

                      <p className="mt-1 text-xs text-slate-400">
                        Request #{request.id} · Status: {request.status}
                      </p>

                    </div>
                  ))}

                </div>
              ) : (
                <p className="mt-5 rounded-xl bg-slate-50 p-6 text-center text-sm text-slate-500">
                  No blood requests yet. Submit your first request above.
                </p>
              )}

            </section>

          </div>
        )}

        {/* INFORMATION CARDS */}
        <section className="mt-8 grid gap-5 md:grid-cols-2">

          <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">
            <MapPin className="text-red-600" size={24} />

            <h3 className="mt-4 font-bold text-slate-900">
              Donor discovery
            </h3>

            <p className="mt-2 text-sm leading-6 text-slate-500">
              Find potential donors using blood group compatibility and location.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-100 bg-white p-6 shadow-sm">
            <Activity className="text-red-600" size={24} />

            <h3 className="mt-4 font-bold text-slate-900">
              Community impact
            </h3>

            <p className="mt-2 text-sm leading-6 text-slate-500">
              BloodLife helps connect voluntary donors with people seeking blood.
            </p>
          </div>

        </section>

        {/* FOOTER NOTICE */}
        <p className="mt-8 text-center text-xs leading-5 text-slate-400">
          BloodLife is a community connection platform, not an emergency
          medical service. For urgent needs, contact hospitals and blood banks
          directly.
        </p>

      </main>
    </div>
  )
}

export default DashboardPage
