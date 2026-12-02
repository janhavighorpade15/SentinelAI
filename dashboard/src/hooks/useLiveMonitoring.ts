import { useEffect, useMemo, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'

import { alertService } from '@/services/api/alertService'
import { authService } from '@/services/api/authService'
import { cameraService } from '@/services/api/cameraService'
import { getAiChannelWebSocketUrl } from '@/services/api/realtimeService'
import { clearSessionTokens, getAccessToken, getRefreshToken, hasAccessToken, setSessionTokens } from '@/services/auth/session'
import type { AlertApiRecord, CameraApiRecord, CameraStatusApiRecord } from '@/types/api'
import type { CameraLiveEvent, CameraOverlayDetection } from '@/types/monitoring'

interface DetectionPayload {
  detection: {
    id: string
    camera_id?: string | null
    track_id: number
    bounding_box: { x: number; y: number; width: number; height: number }
    confidence: number
    frame_timestamp: string
    payload_metadata?: {
      zone_name?: string
      rule_name?: string
      inference_ms?: number
    }
  }
}

interface AlertRealtimePayload {
  alert: {
    id: string
    title: string
    severity: string
    status: string
  }
}

interface CameraStatusRealtimePayload {
  camera_id: string
  status: string
  health_status: string
}

function normalizeSeverity(value: string): 'low' | 'medium' | 'high' | 'critical' {
  const normalized = value.toLowerCase()
  if (normalized === 'low' || normalized === 'medium' || normalized === 'high' || normalized === 'critical') {
    return normalized
  }
  return 'medium'
}

function normalizeAlertStatus(value: string): 'open' | 'acknowledged' | 'closed' {
  const normalized = value.toLowerCase()
  if (normalized === 'open' || normalized === 'acknowledged' || normalized === 'closed') {
    return normalized
  }
  return 'open'
}

function toLiveEvent(item: AlertApiRecord): CameraLiveEvent {
  return {
    id: item.id,
    timestamp: item.created_at,
    camera: item.camera_id ?? 'unknown-camera',
    cameraId: item.camera_id ?? undefined,
    zone: 'N/A',
    rule: item.title,
    severity: normalizeSeverity(item.severity),
    status: normalizeAlertStatus(item.status),
  }
}

export function useLiveMonitoring() {
  const authenticated = hasAccessToken()
  const [realtimeEvents, setRealtimeEvents] = useState<CameraLiveEvent[]>([])
  const [realtimeCameraStatuses, setRealtimeCameraStatuses] = useState<Record<string, CameraStatusRealtimePayload>>({})
  const [detectionByCamera, setDetectionByCamera] = useState<Record<string, CameraOverlayDetection[]>>({})

  const reconnectTimers = useRef<number[]>([])

  const camerasQuery = useQuery({
    queryKey: ['monitoring-cameras'],
    queryFn: async () => {
      const response = await cameraService.list({ page: 1, size: 100 })
      return response.items
    },
    enabled: authenticated,
    staleTime: 15_000,
    retry: 2,
  })

  const statusesQuery = useQuery({
    queryKey: ['monitoring-camera-statuses'],
    queryFn: () => cameraService.listStatus(),
    enabled: authenticated,
    staleTime: 10_000,
    retry: 2,
  })

  const alertsQuery = useQuery({
    queryKey: ['monitoring-live-alerts'],
    queryFn: async () => {
      const response = await alertService.list({ page: 1, size: 50 })
      return response.items.map(toLiveEvent)
    },
    enabled: authenticated,
    staleTime: 5_000,
    retry: 2,
  })

  useEffect(() => {
    if (!getAccessToken()) {
      return
    }

    let disposed = false
    const sockets: WebSocket[] = []

    const parseTokenExp = (token: string): number | null => {
      try {
        const parts = token.split('.')
        if (parts.length < 2) {
          return null
        }
        const payload = JSON.parse(atob(parts[1].replace(/-/g, '+').replace(/_/g, '/'))) as { exp?: number }
        return typeof payload.exp === 'number' ? payload.exp : null
      } catch {
        return null
      }
    }

    const ensureAccessToken = async (): Promise<string | null> => {
      const token = getAccessToken()
      if (!token) {
        return null
      }

      const exp = parseTokenExp(token)
      const now = Math.floor(Date.now() / 1000)
      if (exp === null || exp > now + 30) {
        return token
      }

      const refreshToken = getRefreshToken()
      if (!refreshToken) {
        clearSessionTokens()
        return null
      }

      try {
        const refreshed = await authService.refresh({ refresh_token: refreshToken })
        setSessionTokens({
          accessToken: refreshed.access_token,
          refreshToken: refreshed.refresh_token,
          tokenType: refreshed.token_type,
        })
        return refreshed.access_token
      } catch {
        clearSessionTokens()
        return null
      }
    }

    const connect = async (channel: 'new_alert' | 'camera_status' | 'new_detection', attempt = 0) => {
      const token = await ensureAccessToken()
      if (!token || disposed) {
        return
      }

      const ws = new WebSocket(getAiChannelWebSocketUrl(channel, token))
      sockets.push(ws)

      ws.onmessage = (event) => {
        if (channel === 'new_alert') {
          const payload = JSON.parse(event.data) as AlertRealtimePayload
          const nowIso = new Date().toISOString()
          const liveEvent: CameraLiveEvent = {
            id: payload.alert.id,
            timestamp: nowIso,
            camera: 'live-camera',
            zone: 'N/A',
            rule: payload.alert.title,
            severity: normalizeSeverity(payload.alert.severity),
            status: normalizeAlertStatus(payload.alert.status),
          }
          setRealtimeEvents((prev) => [liveEvent, ...prev.filter((item) => item.id !== liveEvent.id)].slice(0, 100))
        }

        if (channel === 'camera_status') {
          const payload = JSON.parse(event.data) as CameraStatusRealtimePayload
          setRealtimeCameraStatuses((prev) => ({ ...prev, [payload.camera_id]: payload }))
        }

        if (channel === 'new_detection') {
          const payload = JSON.parse(event.data) as DetectionPayload
          const cameraId = payload.detection.camera_id
          if (!cameraId) {
            return
          }
          const detection: CameraOverlayDetection = {
            id: payload.detection.id,
            trackId: payload.detection.track_id,
            ruleName: payload.detection.payload_metadata?.rule_name ?? 'rule',
            zoneName: payload.detection.payload_metadata?.zone_name ?? 'zone',
            confidence: payload.detection.confidence,
            inferenceMs: payload.detection.payload_metadata?.inference_ms ?? 0,
            bbox: payload.detection.bounding_box,
            timestamp: payload.detection.frame_timestamp,
          }

          setDetectionByCamera((prev) => ({
            ...prev,
            [cameraId]: [detection, ...(prev[cameraId] ?? []).slice(0, 5)],
          }))
        }
      }

      ws.onclose = () => {
        if (disposed) {
          return
        }
        const timeout = Math.min(8_000, 1_000 * 2 ** attempt)
        const timer = window.setTimeout(() => {
          void connect(channel, attempt + 1)
        }, timeout)
        reconnectTimers.current.push(timer)
      }
    }

    void connect('new_alert')
    void connect('camera_status')
    void connect('new_detection')

    return () => {
      disposed = true
      for (const timer of reconnectTimers.current) {
        window.clearTimeout(timer)
      }
      reconnectTimers.current = []
      for (const socket of sockets) {
        socket.close()
      }
    }
  }, [authenticated])

  const camerasById = useMemo(() => {
    const map: Record<string, CameraApiRecord> = {}
    for (const camera of camerasQuery.data ?? []) {
      map[camera.id] = camera
    }
    return map
  }, [camerasQuery.data])

  const statusList = useMemo((): CameraStatusApiRecord[] => statusesQuery.data ?? [], [statusesQuery.data])

  const baseStatusMap = useMemo(() => {
    const map: Record<string, CameraStatusRealtimePayload> = {}
    for (const status of statusList) {
      map[status.camera_id] = {
        camera_id: status.camera_id,
        status: status.status,
        health_status: status.health_status,
      }
    }
    return map
  }, [statusList])

  const mergedStatuses = useMemo(
    () => ({ ...baseStatusMap, ...realtimeCameraStatuses }),
    [baseStatusMap, realtimeCameraStatuses],
  )

  const mergedEvents = useMemo(() => {
    const base = alertsQuery.data ?? []
    const dedup = new Map<string, CameraLiveEvent>()
    for (const event of realtimeEvents) {
      dedup.set(event.id, event)
    }
    for (const event of base) {
      if (!dedup.has(event.id)) {
        dedup.set(event.id, event)
      }
    }
    return Array.from(dedup.values())
  }, [alertsQuery.data, realtimeEvents])

  return {
    cameras: camerasQuery.data ?? [],
    camerasById,
    statuses: statusList,
    statusRealtimeByCameraId: mergedStatuses,
    liveEvents: mergedEvents,
    detectionByCamera,
    isLoading: camerasQuery.isLoading || statusesQuery.isLoading || alertsQuery.isLoading,
    isError: camerasQuery.isError || statusesQuery.isError || alertsQuery.isError,
    refetch: () => {
      void camerasQuery.refetch()
      void statusesQuery.refetch()
      void alertsQuery.refetch()
    },
  }
}
