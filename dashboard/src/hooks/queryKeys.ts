export const queryKeys = {
  dashboard: ['dashboard'] as const,
  metrics: ['metrics'] as const,
  cameras: ['cameras'] as const,
  camera: (id: string) => ['cameras', id] as const,
  events: (page: number, size: number, severity?: string, status?: string, cameraId?: string) =>
    ['events', { page, size, severity, status, cameraId }] as const,
  evidence: (page: number, size: number, search?: string, cameraId?: string, dateFrom?: string, dateTo?: string) =>
    ['evidence', { page, size, search, cameraId, dateFrom, dateTo }] as const,
  alerts: (page = 1, size = 20, search?: string, severity?: string, status?: string, cameraId?: string, sortBy?: string, sortOrder?: string) =>
    ['alerts', { page, size, search, severity, status, cameraId, sortBy, sortOrder }] as const,
  performance: ['performance'] as const,
  health: ['health'] as const,
}
