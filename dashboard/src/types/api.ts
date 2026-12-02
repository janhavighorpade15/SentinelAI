export interface PaginationMeta {
  page: number
  size: number
  total: number
  total_pages: number
}

export interface PaginatedResponse<T> {
  items: T[]
  meta: PaginationMeta
}

export interface ServiceHealth {
  status: string
  detail?: string | null
}

export interface HealthCheckResponse {
  status: string
  app_name: string
  version: string
  environment: string
  database: ServiceHealth
  redis: ServiceHealth
}

export interface AiServiceStatusResponse {
  status: string
  online_workers: number
  offline_workers: number
  active_cameras: number
  last_heartbeat?: string | null
}

export interface AiStatisticsResponse {
  detections_today: number
  alerts_today: number
  fps: number
  online_workers: number
  offline_workers: number
  camera_count: number
}

export interface CameraApiRecord {
  id: string
  camera_code: string
  name: string
  location?: string | null
  building?: string | null
  floor?: string | null
  ip_address: string
  rtsp_url: string
  http_url?: string | null
  resolution?: string | null
  status: string
  health_status: string
  fps?: number | null
  stream_type?: string
  ai_enabled?: boolean
  alert_enabled?: boolean
  last_seen?: string | null
  is_active?: boolean
  is_recording?: boolean
  created_at: string
  updated_at: string
}

export interface CameraStatusApiRecord {
  camera_id: string
  camera_code: string
  name: string
  status: string
  health_status: string
  health_score: number
  is_active: boolean
  is_recording: boolean
}

export interface EventApiRecord {
  id: string
  camera_id?: string | null
  event_type: string
  source: string
  severity: string
  confidence?: number | null
  payload: string
  created_at: string
  updated_at: string
}

export interface AlertApiRecord {
  id: string
  camera_id?: string | null
  event_id?: string | null
  title: string
  description?: string | null
  severity: string
  status: string
  camera_name?: string | null
  event_type?: string | null
  confidence?: number | null
  timestamp?: string
  snapshot_id?: string | null
  video_id?: string | null
  snapshot_url?: string | null
  video_url?: string | null
  message?: string | null
  acknowledged?: boolean
  resolved?: boolean
  detection_label?: string | null
  created_at: string
  updated_at: string
}

export interface EvidenceApiRecord {
  id: string
  event_id: string
  camera_id?: string | null
  camera_name: string
  event_type: string
  confidence: number
  severity: string
  timestamp: string
  detection_label?: string | null
  message?: string | null
  snapshot_path?: string | null
  video_clip_path?: string | null
  snapshot_url?: string | null
  video_url?: string | null
  metadata?: Record<string, unknown>
}

export interface AuthTokenPair {
  token_type: string
  access_token: string
  refresh_token: string
  expires_in: number
}

export interface UserRoleRead {
  id?: string
  name?: string
  description?: string | null
}

export interface UserRead {
  id: string
  email: string
  full_name?: string | null
  is_active: boolean
  is_superuser: boolean
  created_at: string
  updated_at: string
  is_deleted?: boolean
  deleted_at?: string | null
  roles?: UserRoleRead[]
}

export interface AuthResponse extends AuthTokenPair {
  user: UserRead
}

export interface LoginRequest {
  email: string
  password: string
}

export interface RefreshRequest {
  refresh_token: string
}
