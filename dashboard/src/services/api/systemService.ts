import { apiClient } from '@/services/api/client'
import type { AiServiceStatusResponse, AiStatisticsResponse, HealthCheckResponse } from '@/types/api'

export const systemService = {
  async getHealth() {
    const { data } = await apiClient.get<HealthCheckResponse>('/health')
    return data
  },
  async getAiStatus() {
    const { data } = await apiClient.get<AiServiceStatusResponse>('/api/v1/ai/status')
    return data
  },
  async getAiStatistics() {
    const { data } = await apiClient.get<AiStatisticsResponse>('/api/v1/ai/statistics')
    return data
  },
}
