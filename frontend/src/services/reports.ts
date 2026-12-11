import api from './api'

export type AbuseReportCategory = 'account' | 'request' | 'donor_contact' | 'fraud' | 'other'

export interface AbuseReport {
  id: number
  reporter_user_id: number
  reported_user_id: number | null
  request_id: number | null
  category: AbuseReportCategory
  description: string
  status: 'OPEN' | 'UNDER_REVIEW' | 'RESOLVED' | 'DISMISSED'
  resolution: string | null
  reviewed_by_user_id: number | null
  reviewed_at: string | null
  created_at: string
  updated_at: string
}

export const createAbuseReport = async (data: {
  category: AbuseReportCategory
  description: string
  reported_user_id?: number
  request_id?: number
}) => {
  const response = await api.post<AbuseReport>('/api/reports', data)
  return response.data
}

export const getAdminReports = async (status?: string) => {
  const response = await api.get<AbuseReport[]>('/api/reports', { params: status ? { status } : undefined })
  return response.data
}

export const resolveAdminReport = async (reportId: number, action: 'resolve' | 'dismiss', resolution: string) => {
  const response = await api.patch<AbuseReport>(`/api/reports/${reportId}/resolve`, { action, resolution })
  return response.data
}
