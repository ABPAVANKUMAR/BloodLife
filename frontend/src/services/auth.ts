import api from './api'

export interface RegisterData {
  full_name: string
  email: string
  password: string
  role: 'donor' | 'requester'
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
}

interface LoginResponse {
  access_token: string
  token_type: string
  user: User
}

// Register a new user
export const registerUser = async (data: RegisterData) => {
  const response = await api.post<User>('/api/auth/register', data)
  return response.data
}

// Login an existing user
export const loginUser = async (data: LoginData) => {
  const response = await api.post<LoginResponse>('/api/auth/login', data)

  sessionStorage.setItem(
    'bloodlife_token',
    response.data.access_token
  )

  return response.data
}

// Get the currently logged-in user
export const getCurrentUser = async () => {
  const response = await api.get<User>('/api/auth/me')
  return response.data
}

// Logout
export const logoutUser = () => {
  sessionStorage.removeItem('bloodlife_token')
}