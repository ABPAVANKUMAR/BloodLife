
import api from './api'

export type BloodGroup =
  | 'A+'
  | 'A-'
  | 'B+'
  | 'B-'
  | 'AB+'
  | 'AB-'
  | 'O+'
  | 'O-'

export type RequestUrgency = 'critical' | 'high' | 'normal'
export type RequestStatus = 'open' | 'matched' | 'fulfilled' | 'cancelled'

export interface DonorProfile {
  id: number
  user_id: number
  blood_group: BloodGroup
  phone: string | null
  city: string
  locality: string | null
  latitude: number | null
  longitude: number | null
  is_available: boolean
  discovery_consent: boolean
  last_donation_date: string | null
}

export interface DonorProfileInput {
  blood_group: BloodGroup
  phone?: string | null
  city: string
  locality?: string | null
  latitude?: number | null
  longitude?: number | null
  discovery_consent?: boolean
  last_donation_date?: string | null
}

export interface NearbyDonor {
  id: number
  blood_group: BloodGroup
  city: string
  locality: string | null
  is_available: boolean
  distance_km: number | null
}

export interface BloodRequest {
  id: number
  requester_id: number
  blood_group: BloodGroup
  units_required: number
  hospital_name: string
  city: string
  locality: string | null
  latitude: number | null
  longitude: number | null
  urgency: RequestUrgency
  status: RequestStatus
  notes: string | null
  created_at: string
  updated_at: string
}

export interface BloodRequestInput {
  blood_group: BloodGroup
  units_required: number
  hospital_name: string
  city: string
  locality?: string | null
  latitude?: number | null
  longitude?: number | null
  urgency: RequestUrgency
  notes?: string | null
}

export interface BloodNotification {
  id: number
  recipient_user_id: number
  request_id: number
  notification_type: string
  title: string
  message: string
  is_read: boolean
  created_at: string
  read_at: string | null
}

export interface UnreadCount {
  unread_count: number
}

// Donor profile
export const getDonorProfile = async () => {
  const response = await api.get<DonorProfile>('/api/donors/me')
  return response.data
}

export const createDonorProfile = async (data: DonorProfileInput) => {
  const response = await api.post<DonorProfile>('/api/donors/me', data)
  return response.data
}

export const updateDonorProfile = async (data: Partial<DonorProfileInput>) => {
  const response = await api.patch<DonorProfile>('/api/donors/me', data)
  return response.data
}

export const updateDonorAvailability = async (is_available: boolean) => {
  const response = await api.patch<DonorProfile>(
    '/api/donors/me/availability',
    { is_available },
  )
  return response.data
}

// Nearby donors
export const getNearbyDonors = async (params: {
  city: string
  latitude: number
  longitude: number
  radius_km?: number
  blood_group?: BloodGroup
  locality?: string
}) => {
  const response = await api.get<NearbyDonor[]>('/api/donors/nearby', {
    params,
  })
  return response.data
}

// Blood requests
export const getMyRequests = async () => {
  const response = await api.get<BloodRequest[]>('/api/requests/my')
  return response.data
}

export const getOpenRequests = async (params?: {
  city?: string
  blood_group?: BloodGroup
}) => {
  const response = await api.get<BloodRequest[]>('/api/requests', {
    params,
  })
  return response.data
}

export const createBloodRequest = async (data: BloodRequestInput) => {
  const response = await api.post<BloodRequest>('/api/requests', data)
  return response.data
}

// Notifications
export const getNotifications = async () => {
  const response = await api.get<BloodNotification[]>('/api/notifications')
  return response.data
}

export const getUnreadCount = async () => {
  const response = await api.get<UnreadCount>(
    '/api/notifications/unread-count',
  )
  return response.data
}

export const markNotificationRead = async (notificationId: number) => {
  const response = await api.patch(
    `/api/notifications/${notificationId}/read`,
  )
  return response.data
}
