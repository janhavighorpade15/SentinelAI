import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { alertService } from '@/services/api/alertService'
import { resolveAuthenticatedMediaUrl } from '@/services/api/client'
import { getAiChannelWebSocketUrl } from '@/services/api/realtimeService'
import { getAccessToken } from '@/services/auth/session'

export default function EventsPage() {
  const navigate = useNavigate()
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [severity, setSeverity] = useState('')
  const [status, setStatus] = useState('')
  const [sortBy, setSortBy] = useState('created_at')
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('desc')
  const [toasts, setToasts] = useState<Array<{ id: string; title: string; camera: string; confidence: string }>>([])

  const alerts = useQuery({
    queryKey: ['alerts-page', { page, search, severity, status, sortBy, sortOrder }],
    queryFn: () =>
      alertService.list({
        page,
        size: 12,
        search: search || undefined,
        severity: severity || undefined,
        status: status || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
      }),
    staleTime: 5000,
  })

  useEffect(() => {
    const token = getAccessToken()
    if (!token) {
      return
    }

    let disposed = false
    let ws: WebSocket | null = null
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null

    const connect = () => {
      if (disposed) {
        return
      }
      ws = new WebSocket(getAiChannelWebSocketUrl('new_alert', token))
      ws.onmessage = () => {
        if (disposed) {
          return
        }
        setToasts((current) => {
          const toast = {
            id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
            title: 'New alert detected',
            camera: 'Live camera feed',
            confidence: 'n/a',
          }
          return [toast, ...current].slice(0, 4)
        })
        void alerts.refetch()
      }
      ws.onclose = () => {
        if (disposed) {
          return
        }
        reconnectTimer = setTimeout(connect, 1500)
      }
    }

    connect()

    return () => {
      disposed = true
      if (reconnectTimer) {
        clearTimeout(reconnectTimer)
      }
      ws?.close()
    }
  }, [alerts.refetch])

  const totalPages = alerts.data?.meta.total_pages ?? 1

  const hasResults = useMemo(() => (alerts.data?.items?.length ?? 0) > 0, [alerts.data?.items])

  const severityTone = (value: string) => {
    if (value === 'critical') {
      return 'danger' as const
    }
    if (value === 'high' || value === 'medium') {
      return 'warning' as const
    }
    return 'default' as const
  }

  const removeToast = (id: string) => {
    setToasts((current) => current.filter((toast) => toast.id !== id))
  }

  const handleDownload = (url: string, fallbackName: string) => {
    const link = document.createElement('a')
    link.href = resolveAuthenticatedMediaUrl(url)
    link.download = fallbackName
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    document.body.appendChild(link)
    link.click()
    link.remove()
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Alerts</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 md:grid-cols-6">
          <Input
            placeholder="Search camera, message, event"
            value={search}
            onChange={(event) => {
              setPage(1)
              setSearch(event.target.value)
            }}
          />
          <Input
            placeholder="Severity: low/medium/high/critical"
            value={severity}
            onChange={(event) => {
              setPage(1)
              setSeverity(event.target.value)
            }}
          />
          <Input
            placeholder="Status: open/acknowledged/resolved/dismissed"
            value={status}
            onChange={(event) => {
              setPage(1)
              setStatus(event.target.value)
            }}
          />
          <select
            className="h-10 rounded-md border border-border bg-background px-3 text-sm"
            value={sortBy}
            onChange={(event) => {
              setPage(1)
              setSortBy(event.target.value)
            }}
          >
            <option value="created_at">Sort: Time</option>
            <option value="severity">Sort: Severity</option>
            <option value="status">Sort: Status</option>
            <option value="title">Sort: Title</option>
          </select>
          <select
            className="h-10 rounded-md border border-border bg-background px-3 text-sm"
            value={sortOrder}
            onChange={(event) => {
              setPage(1)
              setSortOrder(event.target.value as 'asc' | 'desc')
            }}
          >
            <option value="desc">Newest First</option>
            <option value="asc">Oldest First</option>
          </select>
          <Button
            variant="outline"
            onClick={() => {
              setPage(1)
              setSearch('')
              setSeverity('')
              setStatus('')
              setSortBy('created_at')
              setSortOrder('desc')
            }}
          >
            Reset Filters
          </Button>
        </div>

        {alerts.isLoading ? <p className="text-sm text-muted-foreground">Loading alerts...</p> : null}
        {alerts.isError ? <p className="text-sm text-destructive">Unable to load alerts from backend.</p> : null}

        {!alerts.isLoading && !alerts.isError && hasResults ? (
          <div className="overflow-x-auto rounded-md border border-border">
            <table className="w-full min-w-[1100px] text-sm">
              <thead className="bg-muted/40 text-left text-xs uppercase tracking-wide text-muted-foreground">
                <tr>
                  <th className="px-3 py-2">Timestamp</th>
                  <th className="px-3 py-2">Camera</th>
                  <th className="px-3 py-2">Event</th>
                  <th className="px-3 py-2">Confidence</th>
                  <th className="px-3 py-2">Severity</th>
                  <th className="px-3 py-2">Status</th>
                  <th className="px-3 py-2">Thumbnail</th>
                  <th className="px-3 py-2">Actions</th>
                </tr>
              </thead>
              <tbody>
                {alerts.data?.items.map((alert) => (
                  <tr key={alert.id} className="border-t border-border/80">
                    <td className="px-3 py-2">{new Date(alert.timestamp ?? alert.created_at).toLocaleString()}</td>
                    <td className="px-3 py-2">{alert.camera_name ?? 'Unknown Camera'}</td>
                    <td className="px-3 py-2">{alert.event_type ?? alert.title}</td>
                    <td className="px-3 py-2">{typeof alert.confidence === 'number' ? alert.confidence.toFixed(2) : 'n/a'}</td>
                    <td className="px-3 py-2">
                      <Badge variant={severityTone((alert.severity || '').toLowerCase())}>{alert.severity}</Badge>
                    </td>
                    <td className="px-3 py-2 capitalize">{alert.status}</td>
                    <td className="px-3 py-2">
                      {alert.snapshot_url ? (
                        <img src={resolveAuthenticatedMediaUrl(alert.snapshot_url)} alt="thumb" className="h-10 w-16 rounded object-cover" />
                      ) : (
                        <span className="text-xs text-muted-foreground">n/a</span>
                      )}
                    </td>
                    <td className="px-3 py-2">
                      <div className="flex flex-wrap gap-1">
                        <Button size="sm" variant="outline" onClick={() => navigate('/evidence')}>
                          View Evidence
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => navigate('/cameras')}>
                          Open Camera
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={(alert.status || '').toLowerCase() === 'acknowledged' || (alert.status || '').toLowerCase() === 'resolved'}
                          onClick={async () => {
                            await alertService.acknowledge(alert.id)
                            await alerts.refetch()
                          }}
                        >
                          Acknowledge
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={(alert.status || '').toLowerCase() === 'resolved' || (alert.status || '').toLowerCase() === 'dismissed'}
                          onClick={async () => {
                            await alertService.resolve(alert.id)
                            await alerts.refetch()
                          }}
                        >
                          Resolve
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={(alert.status || '').toLowerCase() === 'dismissed'}
                          onClick={async () => {
                            await alertService.dismiss(alert.id)
                            await alerts.refetch()
                          }}
                        >
                          Dismiss
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={!alert.snapshot_url}
                          onClick={() => alert.snapshot_url && handleDownload(alert.snapshot_url, `${alert.id}-snapshot.jpg`)}
                        >
                          Download Snapshot
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={!alert.video_url}
                          onClick={() => alert.video_url && handleDownload(alert.video_url, `${alert.id}-video.mp4`)}
                        >
                          Download Video
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={async () => {
                            await alertService.delete(alert.id)
                            await alerts.refetch()
                          }}
                        >
                          Delete
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}

        {!alerts.isLoading && !alerts.isError && !hasResults ? (
          <p className="text-sm text-muted-foreground">No alerts found for the selected filters.</p>
        ) : null}

        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" disabled={page <= 1} onClick={() => setPage((value) => Math.max(1, value - 1))}>
              Previous
            </Button>
            <Button
              size="sm"
              variant="outline"
              disabled={page >= totalPages}
              onClick={() => setPage((value) => Math.min(totalPages, value + 1))}
            >
              Next
            </Button>
          </div>
        </div>

        {toasts.length > 0 ? (
          <div className="fixed bottom-4 right-4 z-50 flex w-[360px] flex-col gap-2">
            {toasts.map((toast) => (
              <div key={toast.id} className="rounded-md border border-danger/40 bg-card p-3 shadow-lg">
                <p className="text-sm font-semibold">Restricted Zone Alert</p>
                <p className="text-xs text-muted-foreground">Camera: {toast.camera}</p>
                <p className="text-xs text-muted-foreground">Confidence: {toast.confidence}</p>
                <div className="mt-2 flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => navigate('/evidence')}>
                    View
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => removeToast(toast.id)}>
                    Dismiss
                  </Button>
                </div>
              </div>
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  )
}

