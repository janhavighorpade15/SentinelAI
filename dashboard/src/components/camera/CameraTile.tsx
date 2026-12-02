import { memo, useState } from 'react'
import { motion } from 'framer-motion'
import { Camera, Expand, Pause, Play, RefreshCcw, Volume2, VolumeX } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { getAccessToken } from '@/services/auth/session'
import type { CameraApiRecord } from '@/types/api'
import type { CameraLiveEvent, CameraOverlayDetection, CameraStreamDescriptor } from '@/types/monitoring'
import { cn } from '@/utils/cn'

function severityVariant(severity: CameraLiveEvent['severity'] | undefined): 'default' | 'warning' | 'danger' {
  if (severity === 'critical' || severity === 'high') {
    return 'danger'
  }
  if (severity === 'medium') {
    return 'warning'
  }
  return 'default'
}

function connectionVariant(status: string): 'success' | 'warning' | 'danger' | 'default' {
  if (status === 'connected') {
    return 'success'
  }
  if (status === 'reconnecting') {
    return 'warning'
  }
  if (status === 'error' || status === 'offline') {
    return 'danger'
  }
  return 'default'
}

export const CameraTile = memo(function CameraTile({
  camera,
  stream,
  latestEvent,
  detections,
  streamStatus,
  aiStatus,
  backendConnection,
  currentTime,
  isVisible,
  highlight,
  onDropCamera,
}: {
  camera: CameraApiRecord | null
  stream: CameraStreamDescriptor
  latestEvent?: CameraLiveEvent
  detections: CameraOverlayDetection[]
  streamStatus: string
  aiStatus: string
  backendConnection: string
  currentTime: string
  isVisible: boolean
  highlight: boolean
  onDropCamera: (payload: string) => void
}) {
  const [paused, setPaused] = useState(false)
  const [muted, setMuted] = useState(true)
  const [streamError, setStreamError] = useState(false)
  const [refreshSeed, setRefreshSeed] = useState(0)

  const mjpegSourceUrl = (() => {
    if (stream.protocol !== 'mjpeg' || !stream.sourceUrl) {
      return stream.sourceUrl
    }
    const token = getAccessToken()
    if (!token) {
      return stream.sourceUrl
    }
    try {
      const url = new URL(stream.sourceUrl)
      url.searchParams.set('token', token)
      return url.toString()
    } catch {
      const separator = stream.sourceUrl.includes('?') ? '&' : '?'
      return `${stream.sourceUrl}${separator}token=${encodeURIComponent(token)}`
    }
  })()

  if (!camera) {
    return (
      <div
        className="flex h-full min-h-[250px] items-center justify-center rounded-md border border-dashed border-border bg-muted/10 text-sm text-muted-foreground"
        onDragOver={(event) => event.preventDefault()}
        onDrop={(event) => {
          event.preventDefault()
          const payload = event.dataTransfer.getData('text/plain')
          onDropCamera(payload)
        }}
      >
      </div>
    )
  }

  return (
    <motion.article
      className={cn(
        'relative h-full min-h-[250px] overflow-hidden rounded-md border bg-card/70',
        highlight ? 'border-red-500' : 'border-border',
      )}
      animate={highlight ? { boxShadow: ['0 0 0 rgba(220,38,38,0)', '0 0 16px rgba(220,38,38,0.45)', '0 0 0 rgba(220,38,38,0)'] } : {}}
      transition={highlight ? { duration: 0.9, repeat: 2 } : undefined}
      draggable
      onDragOver={(event) => event.preventDefault()}
      onDrop={(event) => {
        event.preventDefault()
        const payload = event.dataTransfer.getData('text/plain')
        onDropCamera(payload)
      }}
    >
      <header className="z-10 flex items-center justify-between gap-2 border-b border-border/80 bg-background/80 px-2 py-1 text-xs">
        <div className="min-w-0">
          <p className="truncate font-semibold">{camera.name}</p>
          <p className="truncate text-muted-foreground">{camera.location ?? 'Unknown location'}</p>
        </div>
        <div className="flex items-center gap-1">
          <Badge variant={connectionVariant(streamStatus)}>{streamStatus}</Badge>
          {latestEvent ? <Badge variant={severityVariant(latestEvent.severity)}>{latestEvent.severity}</Badge> : null}
        </div>
      </header>

      <div className="relative h-[58%] bg-black">
        {stream.protocol === 'mjpeg' && mjpegSourceUrl && !paused && isVisible ? (
          <img
            key={`${mjpegSourceUrl}-${refreshSeed}`}
            src={mjpegSourceUrl}
            alt={camera.name}
            className="h-full w-full object-cover"
            onError={() => setStreamError(true)}
            onLoad={() => setStreamError(false)}
          />
        ) : null}

        {(stream.protocol !== 'mjpeg' || !stream.sourceUrl || paused || !isVisible || streamError) && (
          <div className="flex h-full w-full items-center justify-center text-xs text-slate-300">
            {stream.protocol === 'webrtc' ? 'WebRTC adapter interface ready' : null}
            {stream.protocol === 'websocket' ? 'WebSocket adapter interface ready' : null}
            {stream.protocol === 'none' ? 'No stream endpoint exposed by backend' : null}
            {streamError ? 'Stream unavailable' : null}
            {paused ? 'Paused' : null}
            {!isVisible ? 'Hidden stream paused' : null}
          </div>
        )}

        {detections.map((detection) => (
          <div
            key={detection.id}
            className="pointer-events-none absolute border border-cyan-400"
            style={{
              left: `${Math.min(95, detection.bbox.x)}%`,
              top: `${Math.min(95, detection.bbox.y)}%`,
              width: `${Math.max(3, Math.min(40, detection.bbox.width))}%`,
              height: `${Math.max(3, Math.min(40, detection.bbox.height))}%`,
            }}
          >
            <div className="bg-cyan-500/80 px-1 text-[10px] text-black">ID {detection.trackId}</div>
          </div>
        ))}

        <div className="pointer-events-none absolute left-2 top-2 flex gap-1 text-[10px]">
          <Badge variant="default">{camera.name}</Badge>
          <Badge variant="default">FPS {camera.fps ?? 0}</Badge>
          <Badge variant="default">Inference {detections[0]?.inferenceMs ?? 0}ms</Badge>
          <Badge variant="default">Rule {detections[0]?.ruleName ?? 'n/a'}</Badge>
          <Badge variant="default">Zone {detections[0]?.zoneName ?? 'n/a'}</Badge>
          <Badge variant="default">Backend {backendConnection}</Badge>
        </div>
      </div>

      <footer className="space-y-1 px-2 py-2 text-[11px]">
        <div className="grid grid-cols-2 gap-1 text-muted-foreground">
          <p>Status: {camera.status}</p>
          <p>FPS: {camera.fps ?? 0}</p>
          <p>Resolution: {camera.resolution ?? 'N/A'}</p>
          <p>AI: {aiStatus}</p>
          <p>Backend: {backendConnection}</p>
          <p>Last Event: {latestEvent?.rule ?? 'none'}</p>
          <p className="col-span-2">Current Time: {currentTime}</p>
        </div>
        <div className="flex items-center gap-1">
          <Button size="sm" variant="outline" onClick={() => setPaused((value) => !value)}>
            {paused ? <Play className="mr-1 size-3" /> : <Pause className="mr-1 size-3" />} {paused ? 'Resume' : 'Pause'}
          </Button>
          <Button size="sm" variant="outline" onClick={() => setMuted((value) => !value)}>
            {muted ? <VolumeX className="size-3" /> : <Volume2 className="size-3" />}
          </Button>
          <Button size="sm" variant="outline" onClick={() => setRefreshSeed((value) => value + 1)}>
            <RefreshCcw className="size-3" />
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={(event) => {
              const target = event.currentTarget.closest('article')
              if (!target) {
                return
              }
              if (document.fullscreenElement) {
                void document.exitFullscreen()
              } else {
                void target.requestFullscreen()
              }
            }}
          >
            <Expand className="size-3" />
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={() => {
              if (stream.sourceUrl) {
                const link = document.createElement('a')
                link.href = stream.sourceUrl
                link.download = `${camera.name.replace(/\s+/g, '-').toLowerCase()}-snapshot.jpg`
                link.click()
              }
            }}
          >
            <Camera className="size-3" />
          </Button>
        </div>
      </footer>
    </motion.article>
  )
})
