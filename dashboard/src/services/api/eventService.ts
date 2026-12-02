import { apiClient } from '@/services/api/client'
import type { EventApiRecord, PaginatedResponse } from '@/types/api'

const EVENTS_PREFIX = '/api/v1/events'

export interface EventsParams {
  page?: number
  size?: number
}

export const eventService = {
  async list(params: EventsParams = {}) {
    const { data } = await apiClient.get<PaginatedResponse<EventApiRecord>>(EVENTS_PREFIX, {
      params: {
        page: params.page ?? 1,
        size: params.size ?? 20,
      },
    })
    return data
  },
  async getById(id: string) {
    const { data } = await apiClient.get<EventApiRecord>(`${EVENTS_PREFIX}/${id}`)
    return data
  },
}
