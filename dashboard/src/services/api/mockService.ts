import type {
  AlertRecord,
  CameraOverview,
  DashboardMetrics,
  PerformancePoint,
  SystemHealth,
} from '@/types/dashboard'
import {
  mockAlerts,
  mockCameras,
  mockDashboardMetrics,
  mockPerformance,
  mockSystemHealth,
} from '@/services/mockData'

const delay = async (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms))

export const dashboardService = {
  getMetrics: async (): Promise<DashboardMetrics> => {
    await delay(220)
    return mockDashboardMetrics
  },
  getCameras: async (): Promise<CameraOverview[]> => {
    await delay(260)
    return mockCameras
  },
  getAlerts: async (): Promise<AlertRecord[]> => {
    await delay(280)
    return mockAlerts
  },
  getPerformance: async (): Promise<PerformancePoint[]> => {
    await delay(240)
    return mockPerformance
  },
  getSystemHealth: async (): Promise<SystemHealth> => {
    await delay(220)
    return mockSystemHealth
  },
}
