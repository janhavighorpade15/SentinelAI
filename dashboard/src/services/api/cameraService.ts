import { apiClient } from '@/services/api/client'
import type { CameraApiRecord, CameraStatusApiRecord, PaginatedResponse } from '@/types/api'

const CAMERAS_PREFIX = '/api/v1/cameras'

export interface CameraListParams {
  page?: number
  size?: number
  search?: string
  sort_by?: string
}

export const cameraService = {
  async list(params: CameraListParams = {}) {
    const { data } = await apiClient.get<PaginatedResponse<CameraApiRecord>>(CAMERAS_PREFIX, {
      params: {
        page: params.page ?? 1,
        size: params.size ?? 20,
        search: params.search,
        sort_by: params.sort_by ?? '-created_at',
      },
    })
    return data
  },

  async getById(id: string) {
    const { data } = await apiClient.get<CameraApiRecord>(`${CAMERAS_PREFIX}/${id}`)
    return data
  },

  async listStatus() {
    const { data } = await apiClient.get<CameraStatusApiRecord[]>(`${CAMERAS_PREFIX}/status/all`)
    return data
  },
}
