import { apiClient } from '@/services/api/client'
import type { AlertApiRecord, PaginatedResponse } from '@/types/api'

const ALERTS_PREFIX = '/api/v1/alerts'

export interface AlertsParams {
  page?: number
  size?: number
  search?: string
  severity?: string
  status?: string
  camera_id?: string
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}

export const alertService = {
  async list(params: AlertsParams = {}) {
    const { data } = await apiClient.get<PaginatedResponse<AlertApiRecord>>(ALERTS_PREFIX, {
      params: {
        page: params.page ?? 1,
        size: params.size ?? 20,
        severity: params.severity,
        status: params.status,
        camera_id: params.camera_id,
        search: params.search,
        sort_by: params.sort_by,
        sort_order: params.sort_order,
      },
    })
    return data
  },

  async getById(id: string) {
    const { data } = await apiClient.get<AlertApiRecord>(`${ALERTS_PREFIX}/${id}`)
    return data
  },

  async acknowledge(id: string) {
    const { data } = await apiClient.patch<AlertApiRecord>(`${ALERTS_PREFIX}/${id}/acknowledge`)
    return data
  },

  async resolve(id: string) {
    const { data } = await apiClient.patch<AlertApiRecord>(`${ALERTS_PREFIX}/${id}/resolve`)
    return data
  },

  async dismiss(id: string) {
    const { data } = await apiClient.patch<AlertApiRecord>(`${ALERTS_PREFIX}/${id}/dismiss`)
    return data
  },

  async delete(id: string) {
    await apiClient.delete(`${ALERTS_PREFIX}/${id}`)
  },
}
