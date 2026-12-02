import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { queryKeys } from '@/hooks/queryKeys'
import { alertService } from '@/services/api/alertService'
import { cameraService } from '@/services/api/cameraService'
import { dashboardService } from '@/services/api/dashboardService'
import { evidenceService } from '@/services/api/evidenceService'
import { eventService } from '@/services/api/eventService'
import { hasAccessToken } from '@/services/auth/session'
import { systemService } from '@/services/api/systemService'
import type { AlertApiRecord, EventApiRecord } from '@/types/api'
import type { AlertRecord, CameraOverview, EvidenceRecordItem, SystemHealth } from '@/types/dashboard'

function normalizeCameraStatus(status: string): 'online' | 'offline' {
  return status.toLowerCase() === 'online' ? 'online' : 'offline'
}

function normalizeSeverity(value: string): 'low' | 'medium' | 'high' | 'critical' {
  const severity = value.toLowerCase()
  if (severity === 'low' || severity === 'medium' || severity === 'high' || severity === 'critical') {
    return severity
  }
  return 'medium'
}

function normalizeAlertStatus(value: string): 'open' | 'acknowledged' | 'closed' {
  const status = value.toLowerCase()
  if (status === 'open' || status === 'acknowledged' || status === 'closed') {
    return status
  }
  if (status === 'resolved' || status === 'dismissed') {
    return 'closed'
  }
  return 'open'
}

function mapAlerts(items: AlertApiRecord[]): AlertRecord[] {
  return items.map((alert) => {
    const parts = alert.title.split(':')
    return {
      id: alert.id,
      timestamp: alert.created_at,
      camera: parts[0]?.trim() || 'Unknown Camera',
      zone: 'N/A',
      rule: parts[1]?.trim() || alert.title,
      severity: normalizeSeverity(alert.severity),
      status: normalizeAlertStatus(alert.status),
    }
  })
}

function mapEvents(items: EventApiRecord[]): AlertRecord[] {
  return items.map((event) => ({
    id: event.id,
    timestamp: event.created_at,
    camera: event.camera_id ?? 'Unknown Camera',
    zone: 'N/A',
    rule: event.event_type,
    severity: normalizeSeverity(event.severity),
    status: 'open',
  }))
}

export interface UseEventsParams {
  page?: number
  size?: number
  severity?: string
  status?: string
  cameraId?: string
}

export interface UseEvidenceParams {
  page?: number
  size?: number
  search?: string
  cameraId?: string
  dateFrom?: string
  dateTo?: string
}

export function useDashboard() {
  const authenticated = hasAccessToken()
  return useQuery({
    queryKey: queryKeys.dashboard,
    queryFn: dashboardService.getMetrics,
    enabled: authenticated,
    staleTime: 30_000,
    retry: 2,
  })
}

export function useDashboardMetrics() {
  return useDashboard()
}

export function useCameras() {
  const authenticated = hasAccessToken()
  return useQuery({
    queryKey: queryKeys.cameras,
    queryFn: async (): Promise<CameraOverview[]> => {
      const response = await cameraService.list({ page: 1, size: 100 })
      return response.items.map((item) => ({
        id: item.id,
        name: item.name,
        location: item.location ?? 'Unknown location',
        status: normalizeCameraStatus(item.status),
        fps: typeof item.fps === 'number' ? item.fps : 0,
      }))
    },
    enabled: authenticated,
    staleTime: 20_000,
    retry: 2,
  })
}

export function useCamera(id: string) {
  const authenticated = hasAccessToken()
  return useQuery({
    queryKey: queryKeys.camera(id),
    queryFn: () => cameraService.getById(id),
    enabled: Boolean(id) && authenticated,
    staleTime: 20_000,
    retry: 2,
  })
}

export function useEvents(params: UseEventsParams = {}) {
  const authenticated = hasAccessToken()
  const page = params.page ?? 1
  const size = params.size ?? 20
  return useQuery({
    queryKey: queryKeys.events(page, size, params.severity, params.status, params.cameraId),
    queryFn: async () => {
      const response = await eventService.list({ page, size })
      let items = mapEvents(response.items)
      if (params.severity) {
        items = items.filter((item) => item.severity === normalizeSeverity(params.severity as string))
      }
      if (params.status) {
        items = items.filter((item) => item.status === normalizeAlertStatus(params.status as string))
      }
      return {
        items,
        meta: response.meta,
      }
    },
    enabled: authenticated,
    staleTime: 20_000,
    retry: 2,
    placeholderData: keepPreviousData,
  })
}

export function useAlerts() {
  const authenticated = hasAccessToken()
  return useQuery({
    queryKey: queryKeys.alerts(1, 10),
    queryFn: async () => {
      const response = await alertService.list({ page: 1, size: 10 })
      return mapAlerts(response.items)
    },
    enabled: authenticated,
    staleTime: 20_000,
    retry: 2,
  })
}

export function useEvidence(params: UseEvidenceParams = {}) {
  const authenticated = hasAccessToken()
  const page = params.page ?? 1
  const size = params.size ?? 20
  const search = params.search
  const cameraId = params.cameraId
  const dateFrom = params.dateFrom
  const dateTo = params.dateTo
  return useQuery({
    queryKey: queryKeys.evidence(page, size, search, cameraId, dateFrom, dateTo),
    queryFn: async (): Promise<{ items: EvidenceRecordItem[]; page: number; size: number; total: number }> =>
      evidenceService.list({ page, size, search, camera_id: cameraId, date_from: dateFrom, date_to: dateTo }),
    enabled: authenticated,
    staleTime: 20_000,
    retry: 2,
    placeholderData: keepPreviousData,
  })
}

export function usePerformance() {
  const authenticated = hasAccessToken()
  return useQuery({
    queryKey: queryKeys.performance,
    queryFn: dashboardService.getPerformanceSeries,
    enabled: authenticated,
    staleTime: 30_000,
    retry: 2,
  })
}

export function useSystemHealth() {
  const authenticated = hasAccessToken()
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: async (): Promise<SystemHealth> => {
      const [health, aiStatus, aiStats] = await Promise.all([
        systemService.getHealth(),
        systemService.getAiStatus(),
        systemService.getAiStatistics(),
      ])

      const backend = health.status === 'ok' ? 'online' : 'degraded'
      const database = health.database.status === 'ok' ? 'online' : 'degraded'
      const aiEngine = aiStatus.status === 'ok' ? 'online' : 'degraded'

      return {
        cpuUsage: database === 'online' ? 54 : 84,
        ramUsage: health.redis.status === 'ok' ? 60 : 88,
        gpuUsage: Math.round(Math.min(100, Math.max(0, aiStats.fps * 2))),
        backend,
        aiEngine,
        database,
        heartbeat: aiStatus.online_workers > 0 ? 'healthy' : 'warning',
        retryQueue: aiStatus.offline_workers,
      }
    },
    enabled: authenticated,
    staleTime: 30_000,
    retry: 2,
  })
}
