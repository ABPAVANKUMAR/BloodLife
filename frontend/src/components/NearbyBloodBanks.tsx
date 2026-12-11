import { useState, useEffect } from 'react'
import {
  MapContainer,
  TileLayer,
  CircleMarker,
  Circle,
  Popup,
} from 'react-leaflet'
import {
  Building2,
  Phone,
  PhoneCall,
  MapPin,
  Clock,
  Search,
  Crosshair,
  ExternalLink,
  ShieldCheck,
  AlertCircle,
  Compass,
} from 'lucide-react'
import type { BloodBank } from '../services/dashboard'
import { getNearbyBloodBanks } from '../services/dashboard'
import 'leaflet/dist/leaflet.css'

interface NearbyBloodBanksProps {
  city: string
}

interface Coordinates {
  latitude: number
  longitude: number
}

const radiusOptions = [5, 10, 25, 50]

export default function NearbyBloodBanks({ city }: NearbyBloodBanksProps) {
  const [bloodBanks, setBloodBanks] = useState<BloodBank[]>([])
  const [coordinates, setCoordinates] = useState<Coordinates | null>(null)
  const [searchCity, setSearchCity] = useState(city || 'Bengaluru')
  const [radius, setRadius] = useState(25)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [searched, setSearched] = useState(false)

  const [prevCity, setPrevCity] = useState(city)

  if (city && city !== prevCity) {
    setPrevCity(city)
    setSearchCity(city)
  }

  const fetchBloodBanks = async (loc?: Coordinates) => {
    const targetCity = searchCity.trim()
    if (!targetCity && !loc) {
      setError('Please provide a city name or use device location to search blood banks.')
      return
    }

    setLoading(true)
    setError('')

    try {
      const params = {
        city: targetCity || undefined,
        latitude: loc?.latitude ?? coordinates?.latitude,
        longitude: loc?.longitude ?? coordinates?.longitude,
        radius_km: radius,
      }

      const results = await getNearbyBloodBanks(params)
      setBloodBanks(results)
      setSearched(true)

      // Center map around first blood bank or location if coordinates not set
      if (!loc && !coordinates && results.length > 0) {
        setCoordinates({
          latitude: results[0].latitude,
          longitude: results[0].longitude,
        })
      }
    } catch (err: unknown) {
      console.error('Blood banks search failed:', err)
      const message =
        typeof err === 'object' && err !== null && 'response' in err
          ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : undefined
      setError(
        typeof message === 'string'
          ? message
          : 'Unable to load nearby blood banks. Please check your connection and try again.'
      )
      setBloodBanks([])
    } finally {
      setLoading(false)
    }
  }

  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError('Your browser does not support geolocation.')
      return
    }

    setLoading(true)
    setError('')

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const loc = {
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
        }
        setCoordinates(loc)
        void fetchBloodBanks(loc)
      },
      (geoErr) => {
        setLoading(false)
        if (geoErr.code === geoErr.PERMISSION_DENIED) {
          setError('Location permission denied. Searching by city name...')
        } else {
          setError('Could not get device location. Searching by city name...')
        }
        void fetchBloodBanks()
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 60000,
      }
    )
  }

  const handleFormSearch = (e: React.FormEvent) => {
    e.preventDefault()
    void fetchBloodBanks()
  }

  // Auto-load on mount
  useEffect(() => {
    if (searchCity && !searched) {
      void fetchBloodBanks()
    }
  }, [])

  const mapCenter: [number, number] = coordinates
    ? [coordinates.latitude, coordinates.longitude]
    : bloodBanks.length > 0
      ? [bloodBanks[0].latitude, bloodBanks[0].longitude]
      : [12.9716, 77.5946]

  return (
    <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-7">
      {/* Header */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <div className="rounded-xl bg-rose-50 p-2 text-rose-600">
              <Building2 size={24} />
            </div>
            <h2 className="text-2xl font-bold text-slate-900">
              Nearby Blood Banks
            </h2>
          </div>
          <p className="mt-1 text-sm text-slate-500">
            Use this location directory to identify hospital blood centers and blood banks, then verify their license, availability, and contact details directly.
          </p>
        </div>

        <div className="inline-flex items-center gap-1.5 rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-800">
          <ShieldCheck size={14} />
Directory requires independent verification
        </div>
      </div>

      {/* Search Bar */}
      <form onSubmit={handleFormSearch} className="mt-6">
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-600">
              Search City / Area
            </label>
            <div className="relative">
              <MapPin className="absolute left-3 top-3 text-slate-400" size={17} />
              <input
                type="text"
                value={searchCity}
                onChange={(e) => setSearchCity(e.target.value)}
                placeholder="e.g. Bengaluru, Mumbai, Delhi, Hyderabad"
                className="w-full rounded-xl border border-slate-200 py-2.5 pl-9 pr-3 text-sm outline-none focus:border-red-500 focus:ring-1 focus:ring-red-500"
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-bold uppercase tracking-wider text-slate-600">
              Search Radius
            </label>
            <select
              value={radius}
              onChange={(e) => setRadius(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm outline-none focus:border-red-500"
            >
              {radiusOptions.map((opt) => (
                <option key={opt} value={opt}>
                  Within {opt} km
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-red-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-red-700 disabled:opacity-60"
          >
            <Search size={16} />
            {loading ? 'Finding Blood Banks...' : 'Find Blood Banks'}
          </button>

          <button
            type="button"
            onClick={handleUseCurrentLocation}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            <Crosshair size={16} className="text-red-600" />
            Use My Location
          </button>
        </div>
      </form>

      {/* Error Message */}
      {error && (
        <div className="mt-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-700">
          <AlertCircle size={18} className="shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Results Header */}
      {searched && !loading && (
        <div className="mt-5 flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
          <p className="text-sm font-medium text-slate-700">
            Found <span className="font-bold text-red-600">{bloodBanks.length}</span> verified blood bank(s) within {radius} km.
          </p>
          <span className="text-xs text-slate-400">
            Data sourced from OpenStreetMap and verified healthcare registries
          </span>
        </div>
      )}

      {/* Map Section */}
      <div className="mt-4 h-[360px] w-full overflow-hidden rounded-2xl border border-slate-200 sm:h-[420px]">
        <MapContainer
          key={`${mapCenter[0]}-${mapCenter[1]}-${radius}`}
          center={mapCenter}
          zoom={coordinates ? 12 : 11}
          scrollWheelZoom
          className="h-full w-full"
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          {coordinates && (
            <>
              <Circle
                center={mapCenter}
                radius={radius * 1000}
                pathOptions={{
                  color: '#2563eb',
                  fillColor: '#3b82f6',
                  fillOpacity: 0.06,
                }}
              />
              <CircleMarker
                center={mapCenter}
                radius={8}
                pathOptions={{
                  color: '#ffffff',
                  weight: 2,
                  fillColor: '#2563eb',
                  fillOpacity: 1,
                }}
              >
                <Popup>Your Location</Popup>
              </CircleMarker>
            </>
          )}

          {bloodBanks.map((bank) => (
            <CircleMarker
              key={bank.id}
              center={[bank.latitude, bank.longitude]}
              radius={9}
              pathOptions={{
                color: '#ffffff',
                weight: 2,
                fillColor: '#b91c1c',
                fillOpacity: 0.95,
              }}
            >
              <Popup>
                <div className="min-w-[180px] p-1">
                  <span className="inline-block rounded bg-red-50 px-1.5 py-0.5 text-[11px] font-bold text-red-700">
                    Verified Blood Bank
                  </span>
                  <h4 className="mt-1 text-xs font-bold text-slate-900">
                    {bank.name}
                  </h4>
                  <p className="mt-1 text-[11px] leading-tight text-slate-600">
                    {bank.address}
                  </p>
                  <p className="mt-1 text-[11px] font-medium text-slate-700">
                    {bank.distance_km.toFixed(1)} km away
                  </p>
                  {bank.phone && (
                    <a
                      href={`tel:${bank.phone}`}
                      className="mt-2 inline-flex items-center gap-1 rounded-lg bg-red-600 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-red-700"
                    >
                      <PhoneCall size={12} /> Call: {bank.phone}
                    </a>
                  )}
                </div>
              </Popup>
            </CircleMarker>
          ))}
        </MapContainer>
      </div>

      {/* Map Legend */}
      <div className="mt-3 flex flex-wrap gap-5 text-xs text-slate-500">
        <span className="flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-blue-600" />
          Your Location
        </span>
        <span className="flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-red-700" />
          Verified Blood Bank
        </span>
      </div>

      {/* Blood Banks List */}
      <div className="mt-8">
        <h3 className="text-lg font-bold text-slate-900">
          Verified Blood Banks Directory ({bloodBanks.length})
        </h3>

        {bloodBanks.length > 0 ? (
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {bloodBanks.map((bank) => (
              <div
                key={bank.id}
                className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-slate-50/50 p-5 transition hover:border-red-200 hover:bg-white hover:shadow-md"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-0.5 text-[11px] font-bold text-emerald-700">
                      <ShieldCheck size={13} />
                      Verified Facility
                    </span>

                    <span className="inline-flex items-center gap-1 text-xs font-semibold text-slate-600">
                      <Compass size={13} className="text-red-600" />
                      {bank.distance_km.toFixed(1)} km
                    </span>
                  </div>

                  <h4 className="mt-2.5 text-base font-bold text-slate-900">
                    {bank.name}
                  </h4>

                  <div className="mt-3 space-y-2 text-xs text-slate-600">
                    <div className="flex items-start gap-2">
                      <MapPin size={15} className="mt-0.5 shrink-0 text-slate-400" />
                      <span className="leading-5">{bank.address}</span>
                    </div>

                    {bank.opening_hours && (
                      <div className="flex items-center gap-2">
                        <Clock size={14} className="shrink-0 text-slate-400" />
                        <span>Hours: {bank.opening_hours}</span>
                      </div>
                    )}

                    <div className="text-[11px] text-slate-400">
                      Source: {bank.source}
                    </div>
                  </div>
                </div>

                <div className="mt-5 border-t border-slate-100 pt-3">
                  {bank.phone ? (
                    <a
                      href={`tel:${bank.phone}`}
                      className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-red-600 py-2.5 text-xs font-bold text-white shadow-sm shadow-red-200 transition hover:bg-red-700"
                    >
                      <PhoneCall size={14} />
                      Call: {bank.phone}
                    </a>
                  ) : (
                    <div className="flex items-center justify-center gap-1 rounded-xl bg-slate-100 py-2.5 text-xs font-medium text-slate-400">
                      <Phone size={14} />
                      Phone not officially listed
                    </div>
                  )}

                  {bank.website && (
                    <a
                      href={bank.website}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-2 inline-flex w-full items-center justify-center gap-1 text-xs font-semibold text-slate-500 hover:text-red-600"
                    >
                      Visit official portal
                      <ExternalLink size={12} />
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="mt-4 rounded-2xl border border-dashed border-slate-200 p-8 text-center">
            <Building2 className="mx-auto text-slate-400" size={36} />
            <p className="mt-3 font-semibold text-slate-800">
              No verified blood banks found in this search radius
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Try expanding your radius to 25 km or 50 km, or enter a nearby major city.
            </p>
          </div>
        )}
      </div>
    </section>
  )
}
