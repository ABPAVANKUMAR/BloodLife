import api from './api'

export interface RegisterData {
  full_name: string
  email: string
  password: string
  role: 'donor' | 'requester'
  phone?: string
  date_of_birth?: string
  gender?: string
  state?: string
  district?: string
  city?: string
  pin_code?: string
  terms_accepted: boolean
  terms_version?: string
}

export interface LoginData {
  email: string
  password: string
}

export interface User {
  id: number
  full_name: string
  email: string
  role: string
  is_active: boolean
  is_verified?: boolean
  email_verification_status?: string
  email_verified_at?: string | null
  risk_score?: number
  risk_level?: string
  review_status?: string
  account_approval_status?: string
  email_admin_approved?: boolean
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: User
}

export interface RegisterResponse extends User {
  verification_message: string
}

export interface MessageResponse {
  message: string
  success: boolean
}

export interface PlatformAnalytics {
  donors: {
    total_registered: number
    currently_available: number
    discovery_consenting: number
    distribution_by_group: Record<string, number>
  }
  requests: {
    total_broadcast: number
    fully_fulfilled: number
    units_requested: number
    units_fulfilled: number
    fulfillment_rate_percent: number
  }
  impact: {
    total_verified_donations: number
    e_certificates_issued: number
    cities_covered: number
    top_active_cities: string[]
  }
}

// Register a new user
export const registerUser = async (data: RegisterData): Promise<RegisterResponse> => {
  const response = await api.post<RegisterResponse>('/api/auth/register', data)
  return response.data
}

// Login an existing user
export const loginUser = async (data: LoginData): Promise<LoginResponse> => {
  const response = await api.post<LoginResponse>('/api/auth/login', data)

  sessionStorage.setItem(
    'bloodlife_token',
    response.data.access_token
  )

  return response.data
}

// Get the currently logged-in user
export const getCurrentUser = async (): Promise<User> => {
  const response = await api.get<User>('/api/auth/me')
  return response.data
}

// Logout (local + server-side revocation)
export const logoutUser = async (): Promise<void> => {
  try {
    await api.post('/api/auth/logout')
  } catch {
    // Continue even if network error on revocation
  } finally {
    sessionStorage.removeItem('bloodlife_token')
  }
}

// Forgot Password
export const forgotPassword = async (email: string): Promise<MessageResponse> => {
  const response = await api.post<MessageResponse>('/api/auth/forgot-password', { email })
  return response.data
}

// Reset Password
export const resetPassword = async (token: string, newPassword: string): Promise<MessageResponse> => {
  const response = await api.post<MessageResponse>('/api/auth/reset-password', {
    token,
    new_password: newPassword,
  })
  return response.data
}


// Delete Account (Tenant cleanup & self-service erasure)
export const deleteMyAccount = async (confirmPhrase: string): Promise<MessageResponse> => {
  const response = await api.delete<MessageResponse>(`/api/auth/me?confirm_phrase=${encodeURIComponent(confirmPhrase)}`)
  sessionStorage.removeItem('bloodlife_token')
  return response.data
}

// Fetch platform live analytics
export const getPlatformAnalytics = async (): Promise<PlatformAnalytics> => {
  const response = await api.get<PlatformAnalytics>('/api/analytics/platform-summary')
  return response.data
}
