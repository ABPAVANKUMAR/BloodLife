import axios from 'axios'

const configuredApiUrl = (
  import.meta.env.VITE_API_BASE_URL ||
  import.meta.env.VITE_API_URL ||
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')
).replace(/\/+$/, '')

if (import.meta.env.PROD && !configuredApiUrl) {
  console.error('Missing VITE_API_BASE_URL environment variable for production API requests.')
}

const api = axios.create({
  baseURL: configuredApiUrl,
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('bloodlife_token')

  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }

  return config
})

export default api