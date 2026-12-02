import type { CameraApiRecord } from '@/types/api'
import type { CameraConnectionStatus, CameraStreamDescriptor, StreamProtocol } from '@/types/monitoring'

interface StreamAdapter {
  protocol: StreamProtocol
  resolve(camera: CameraApiRecord): CameraStreamDescriptor
}

class MjpegStreamAdapter implements StreamAdapter {
  protocol: StreamProtocol = 'mjpeg'

  resolve(camera: CameraApiRecord): CameraStreamDescriptor {
    const url = camera.http_url ?? undefined
    return {
      protocol: 'mjpeg',
      sourceUrl: url,
      backendStatus: 'online',
    }
  }
}

class WebRtcStreamAdapter implements StreamAdapter {
  protocol: StreamProtocol = 'webrtc'

  resolve(camera: CameraApiRecord): CameraStreamDescriptor {
    return {
      protocol: 'webrtc',
      signalingUrl: camera.http_url ?? undefined,
      backendStatus: 'degraded',
    }
  }
}

class WebSocketStreamAdapter implements StreamAdapter {
  protocol: StreamProtocol = 'websocket'

  resolve(camera: CameraApiRecord): CameraStreamDescriptor {
    void camera
    return {
      protocol: 'websocket',
      websocketChannel: 'camera_status',
      backendStatus: 'online',
    }
  }
}

class NullStreamAdapter implements StreamAdapter {
  protocol: StreamProtocol = 'none'

  resolve(camera: CameraApiRecord): CameraStreamDescriptor {
    void camera
    return {
      protocol: 'none',
      backendStatus: 'offline',
    }
  }
}

const adapters: Record<StreamProtocol, StreamAdapter> = {
  mjpeg: new MjpegStreamAdapter(),
  webrtc: new WebRtcStreamAdapter(),
  websocket: new WebSocketStreamAdapter(),
  none: new NullStreamAdapter(),
}

function detectProtocol(camera: CameraApiRecord): StreamProtocol {
  const streamType = (camera.stream_type ?? '').toLowerCase()
  const http = (camera.http_url ?? '').toLowerCase()

  if (http.includes('mjpeg') || http.endsWith('.mjpg') || http.endsWith('.mjpeg')) {
    return 'mjpeg'
  }

  if (http.startsWith('webrtc://') || http.includes('webrtc')) {
    return 'webrtc'
  }

  if (streamType === 'http' && http.length > 0) {
    return 'mjpeg'
  }

  if (streamType === 'hls') {
    return 'websocket'
  }

  return 'none'
}

export function resolveStreamDescriptor(camera: CameraApiRecord): CameraStreamDescriptor {
  const protocol = detectProtocol(camera)
  return adapters[protocol].resolve(camera)
}

export function resolveConnectionStatus(input: {
  streamReady: boolean
  streamError: boolean
  isOffline: boolean
  isReconnecting: boolean
}): CameraConnectionStatus {
  if (input.streamError) {
    return 'error'
  }

  if (input.isOffline) {
    return 'offline'
  }

  if (input.isReconnecting) {
    return 'reconnecting'
  }

  if (input.streamReady) {
    return 'connected'
  }

  return 'disconnected'
}
