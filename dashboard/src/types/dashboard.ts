export interface CameraOverview {
  id: string
  name: string
  location: string
  status: 'online' | 'offline'
  fps: number
}

export interface AlertRecord {
  id: string
  timestamp: string
  camera: string
  zone: string
  rule: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  status: 'open' | 'acknowledged' | 'closed'
}

export interface EvidenceRecordItem {
  id: string
  eventId: string
  cameraId?: string
  camera: string
  zone: string
  rule: string
  eventType?: string
  confidence?: number
  detectionLabel?: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  timestamp: string
  snapshotUrl: string
  videoUrl: string
  metadata: Record<string, unknown>
}

export interface SystemHealth {
  cpuUsage: number
  ramUsage: number
  gpuUsage: number
  backend: 'online' | 'degraded' | 'offline'
  aiEngine: 'online' | 'degraded' | 'offline'
  database: 'online' | 'degraded' | 'offline'
  heartbeat: 'healthy' | 'warning' | 'critical'
  retryQueue: number
}

export interface DashboardMetrics {
  totalCameras: number
  onlineCameras: number
  offlineCameras: number
  todaysAlerts: number
  currentFps: number
  cpuUsage: number
  ramUsage: number
  backendStatus: 'online' | 'offline'
  gpuStatus: 'available' | 'unavailable'
}

export interface PerformancePoint {
  time: string
  fps: number
  cpu: number
  ram: number
}
