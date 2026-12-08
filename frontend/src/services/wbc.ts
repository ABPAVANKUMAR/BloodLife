import api from './api'

export interface WBCRecord {
  id: number
  user_id: number
  test_date: string
  total_wbc_count: number
  ref_range_min: number
  ref_range_max: number
  lab_name?: string | null
  neutrophils_percent?: number | null
  lymphocytes_percent?: number | null
  monocytes_percent?: number | null
  eosinophils_percent?: number | null
  basophils_percent?: number | null
  notes?: string | null
  created_at: string
  status?: string | null
}

export interface WBCRecordInput {
  test_date: string
  total_wbc_count: number
  ref_range_min: number
  ref_range_max: number
  lab_name?: string | null
  neutrophils_percent?: number | null
  lymphocytes_percent?: number | null
  monocytes_percent?: number | null
  eosinophils_percent?: number | null
  basophils_percent?: number | null
  notes?: string | null
}

export const getWBCRecords = async (): Promise<WBCRecord[]> => {
  const response = await api.get<WBCRecord[]>('/api/wbc/records')
  return response.data
}

export const createWBCRecord = async (
  data: WBCRecordInput
): Promise<WBCRecord> => {
  const response = await api.post<WBCRecord>('/api/wbc/records', data)
  return response.data
}

export const deleteWBCRecord = async (id: number): Promise<void> => {
  await api.delete(`/api/wbc/records/${id}`)
}
