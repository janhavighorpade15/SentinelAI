import type { AlertRecord } from '@/types/dashboard'

export type CameraLayoutMode = '1x1' | '2x2' | '3x3' | '4x4'

export type StreamProtocol = 'mjpeg' | 'webrtc' | 'websocket' | 'none'

export type CameraConnectionStatus = 'connected' | 'disconnected' | 'reconnecting' | 'offline' | 'error'

export interface GridLayoutConfig {
  mode: CameraLayoutMode
  columns: number
  slots: number
}

export interface CameraStreamDescriptor {
  protocol: StreamProtocol
  sourceUrl?: string
  signalingUrl?: string
  websocketChannel?: string
  backendStatus: 'online' | 'degraded' | 'offline'
}

export interface CameraOverlayDetection {
  id: string
  trackId: number
  ruleName: string
  zoneName: string
  confidence: number
  inferenceMs: number
  bbox: {
    x: number
    y: number
    width: number
    height: number
  }
  timestamp: string
}

export interface CameraLiveEvent extends AlertRecord {
  cameraId?: string
}

export interface CameraTileRuntimeState {
  paused: boolean
  muted: boolean
  fullscreen: boolean
  refreshSeed: number
}

export interface MonitoringPersistence {
  mode: CameraLayoutMode
  assignments: string[]
}
