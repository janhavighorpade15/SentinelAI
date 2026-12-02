import { apiClient, resolveAuthenticatedMediaUrl } from '@/services/api/client'
import type { EvidenceApiRecord, PaginatedResponse } from '@/types/api'
import type { EvidenceRecordItem } from '@/types/dashboard'

function normalizeSeverity(value: string): 'low' | 'medium' | 'high' | 'critical' {
  const severity = value.toLowerCase()
  if (severity === 'low' || severity === 'medium' || severity === 'high' || severity === 'critical') {
    return severity
  }
  return 'medium'
}

export interface EvidenceParams {
  page?: number
  size?: number
  search?: string
  camera_id?: string
  date_from?: string
  date_to?: string
}

export interface EvidenceResponse {
  items: EvidenceRecordItem[]
  page: number
  size: number
  total: number
}

export const evidenceService = {
  async list(params: EvidenceParams = {}): Promise<EvidenceResponse> {
    const page = params.page ?? 1
    const size = params.size ?? 20
    const { data } = await apiClient.get<PaginatedResponse<EvidenceApiRecord>>('/api/v1/evidence', {
      params: {
        page,
        size,
        search: params.search,
        camera_id: params.camera_id,
        date_from: params.date_from,
        date_to: params.date_to,
      },
    })

    return {
      page: data.meta.page,
      size: data.meta.size,
      total: data.meta.total,
      items: data.items.map((item) => ({
        id: item.id,
        eventId: item.event_id,
        cameraId: item.camera_id ?? undefined,
        camera: item.camera_name,
        zone: 'N/A',
        rule: item.event_type,
        eventType: item.event_type,
        confidence: item.confidence,
        detectionLabel: item.detection_label ?? undefined,
        severity: normalizeSeverity(item.severity),
        timestamp: item.timestamp,
        snapshotUrl: resolveAuthenticatedMediaUrl(item.snapshot_url),
        videoUrl: resolveAuthenticatedMediaUrl(item.video_url),
        metadata: {
          ...(item.metadata ?? {}),
          message: item.message,
        },
      })),
    }
  },

  async delete(eventId: string): Promise<void> {
    await apiClient.delete(`/api/v1/evidence/${eventId}`)
  },
}
