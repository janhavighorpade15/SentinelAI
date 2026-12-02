import { useEffect, useMemo, useRef, useState } from 'react'

import { CameraAssignmentPanel } from '@/components/camera/CameraAssignmentPanel'
import { CameraGrid } from '@/components/camera/CameraGrid'
import { CameraTile } from '@/components/camera/CameraTile'
import { EvidenceDrawer } from '@/components/camera/EvidenceDrawer'
import { LiveEventFeed } from '@/components/camera/LiveEventFeed'
import { Button } from '@/components/ui/button'
import { getLayoutConfig, MonitoringProvider, useMonitoringContext } from '@/context/MonitoringContext'
import { useClock } from '@/hooks/useClock'
import { useLiveMonitoring } from '@/hooks/useLiveMonitoring'
import { resolveConnectionStatus, resolveStreamDescriptor } from '@/services/stream/provider'
import type { CameraLayoutMode, CameraLiveEvent } from '@/types/monitoring'

const modes: CameraLayoutMode[] = ['1x1', '2x2', '3x3', '4x4']

function CamerasMonitoringPage() {
  const { mode, setMode, assignments, assignCameraToSlot, swapSlots } = useMonitoringContext()
  const monitoring = useLiveMonitoring()
  const currentTime = useClock()
  const [search, setSearch] = useState('')
  const [selectedEvent, setSelectedEvent] = useState<CameraLiveEvent | null>(null)
  const [alertHighlights, setAlertHighlights] = useState<Record<string, boolean>>({})
  const seenEventIds = useRef<Set<string>>(new Set())

  const layout = useMemo(() => getLayoutConfig(mode), [mode])

  const filteredCameraPool = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) {
      return monitoring.cameras
    }
    return monitoring.cameras.filter((camera) => {
      const haystack = `${camera.name} ${camera.location ?? ''} ${camera.camera_code}`.toLowerCase()
      return haystack.includes(query)
    })
  }, [monitoring.cameras, search])

  const orderedEvents = useMemo(
    () => [...monitoring.liveEvents].sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()),
    [monitoring.liveEvents],
  )

  const latestEventByCamera = useMemo(() => {
    const map: Record<string, CameraLiveEvent> = {}
    for (const event of orderedEvents) {
      if (event.cameraId && !map[event.cameraId]) {
        map[event.cameraId] = event
      }
    }
    return map
  }, [orderedEvents])

  useEffect(() => {
    const timers: number[] = []
    for (const event of orderedEvents) {
      if (!event.cameraId) {
        continue
      }
      if (seenEventIds.current.has(event.id)) {
        continue
      }

      seenEventIds.current.add(event.id)
      setAlertHighlights((prev) => ({ ...prev, [event.cameraId as string]: true }))
      const timer = window.setTimeout(() => {
        setAlertHighlights((prev) => ({ ...prev, [event.cameraId as string]: false }))
      }, 4500)
      timers.push(timer)
    }

    return () => {
      for (const timer of timers) {
        window.clearTimeout(timer)
      }
    }
  }, [orderedEvents])

  useEffect(() => {
    if (assignments.length > 0 || monitoring.cameras.length === 0) {
      return
    }

    for (let index = 0; index < Math.min(layout.slots, monitoring.cameras.length); index += 1) {
      assignCameraToSlot(index, monitoring.cameras[index].id)
    }
  }, [assignCameraToSlot, assignments.length, layout.slots, monitoring.cameras])

  const handleDrop = (slotIndex: number, payload: string) => {
    if (payload.startsWith('camera:')) {
      assignCameraToSlot(slotIndex, payload.replace('camera:', ''))
      return
    }

    if (payload.startsWith('slot:')) {
      const source = Number(payload.replace('slot:', ''))
      if (!Number.isNaN(source) && source !== slotIndex) {
        swapSlots(source, slotIndex)
      }
    }
  }

  if (monitoring.isLoading) {
    return <div className="text-sm text-muted-foreground">Loading monitoring wall...</div>
  }

  if (monitoring.isError) {
    return <div className="text-sm text-destructive">Unable to load live monitoring data.</div>
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">Live Monitoring</h1>
          <p className="text-sm text-muted-foreground">Enterprise surveillance wall with live status and event triage.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {modes.map((entry) => (
            <Button key={entry} variant={entry === mode ? 'default' : 'outline'} size="sm" onClick={() => setMode(entry)}>
              {entry}
            </Button>
          ))}
          <Button
            size="sm"
            variant="outline"
            onClick={() => {
              if (document.fullscreenElement) {
                void document.exitFullscreen()
              } else {
                void document.documentElement.requestFullscreen()
              }
            }}
          >
            Fullscreen
          </Button>
          <Button size="sm" variant="outline" onClick={monitoring.refetch}>
            Refresh
          </Button>
        </div>
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <div className="space-y-3 xl:col-span-9">
          <CameraAssignmentPanel cameras={filteredCameraPool} query={search} onQueryChange={setSearch} />
          <CameraGrid
            columns={layout.columns}
            slots={layout.slots}
            renderSlot={(slotIndex, isVisible) => {
              const cameraId = assignments[slotIndex]
              const camera = cameraId ? monitoring.camerasById[cameraId] ?? null : null
              const stream = camera
                ? resolveStreamDescriptor(camera)
                : ({ protocol: 'none', backendStatus: 'offline' } as const)
              const statusRealtime = camera ? monitoring.statusRealtimeByCameraId[camera.id] : undefined

              const streamStatus = resolveConnectionStatus({
                streamReady: Boolean(camera && camera.status.toLowerCase() === 'online' && stream.protocol !== 'none'),
                streamError: false,
                isOffline: Boolean(camera && camera.status.toLowerCase() === 'offline'),
                isReconnecting: Boolean(statusRealtime && statusRealtime.status.toLowerCase() === 'degraded'),
              })

              const aiStatus = camera?.ai_enabled ? 'active' : 'disabled'
              const backendConnection = stream.backendStatus
              const latestEvent = camera ? latestEventByCamera[camera.id] : undefined
              const detections = camera ? monitoring.detectionByCamera[camera.id] ?? [] : []

              return (
                <div
                  onDragStart={(event) => event.dataTransfer.setData('text/plain', `slot:${slotIndex}`)}
                  draggable={Boolean(camera)}
                  className="h-full"
                >
                  <CameraTile
                    camera={camera}
                    stream={stream}
                    latestEvent={latestEvent}
                    detections={detections}
                    streamStatus={streamStatus}
                    aiStatus={aiStatus}
                    backendConnection={backendConnection}
                    currentTime={currentTime}
                    isVisible={isVisible}
                    highlight={Boolean(camera && alertHighlights[camera.id])}
                    onDropCamera={(payload) => handleDrop(slotIndex, payload)}
                  />
                </div>
              )
            }}
          />
        </div>
        <div className="xl:col-span-3">
          <LiveEventFeed
            events={orderedEvents}
            onEventClick={(event) => {
              setSelectedEvent(event)
            }}
          />
        </div>
      </div>

      <EvidenceDrawer
        event={selectedEvent}
        onClose={() => {
          setSelectedEvent(null)
        }}
      />
    </div>
  )
}

export default function CamerasPage() {
  return (
    <MonitoringProvider>
      <CamerasMonitoringPage />
    </MonitoringProvider>
  )
}

