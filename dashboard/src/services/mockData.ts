import type {
  AlertRecord,
  CameraOverview,
  DashboardMetrics,
  PerformancePoint,
  SystemHealth,
} from '@/types/dashboard'

const severityCycle: AlertRecord['severity'][] = ['low', 'medium', 'high', 'critical']

export const mockDashboardMetrics: DashboardMetrics = {
  totalCameras: 42,
  onlineCameras: 38,
  offlineCameras: 4,
  todaysAlerts: 17,
  currentFps: 26.3,
  cpuUsage: 62,
  ramUsage: 71,
  backendStatus: 'online',
  gpuStatus: 'available',
}

export const mockCameras: CameraOverview[] = Array.from({ length: 12 }).map((_, index) => ({
  id: `cam-${index + 1}`,
  name: `Camera ${String(index + 1).padStart(2, '0')}`,
  location: ['Main Gate', 'Warehouse', 'Parking', 'Lobby'][index % 4],
  status: index % 5 === 0 ? 'offline' : 'online',
  fps: 22 + (index % 7),
}))

export const mockAlerts: AlertRecord[] = Array.from({ length: 16 }).map((_, index) => ({
  id: `evt-${1000 + index}`,
  timestamp: new Date(Date.now() - index * 1000 * 60 * 14).toISOString(),
  camera: `Camera ${String((index % 8) + 1).padStart(2, '0')}`,
  zone: `Zone-${(index % 5) + 1}`,
  rule: ['Restricted Entry', 'Loitering', 'Line Crossing'][index % 3],
  severity: severityCycle[index % severityCycle.length],
  status: ['open', 'acknowledged', 'closed'][index % 3] as AlertRecord['status'],
}))

export const mockSystemHealth: SystemHealth = {
  cpuUsage: 64,
  ramUsage: 73,
  gpuUsage: 58,
  backend: 'online',
  aiEngine: 'online',
  database: 'online',
  heartbeat: 'healthy',
  retryQueue: 3,
}

export const mockPerformance: PerformancePoint[] = Array.from({ length: 24 }).map((_, index) => ({
  time: `${String(index).padStart(2, '0')}:00`,
  fps: 22 + Math.round(Math.random() * 8),
  cpu: 52 + Math.round(Math.random() * 18),
  ram: 60 + Math.round(Math.random() * 20),
}))
