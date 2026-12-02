import { useMemo, useState } from 'react'
import { Download, Film, Image as ImageIcon, Search, Trash2, X } from 'lucide-react'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useCameras, useEvidence } from '@/hooks/useDashboardData'
import { evidenceService } from '@/services/api/evidenceService'

export default function EvidencePage() {
  const [page, setPage] = useState(1)
  const [search, setSearch] = useState('')
  const [cameraId, setCameraId] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [preview, setPreview] = useState<{ url: string; type: 'image' | 'video'; title: string } | null>(null)
  const [brokenSnapshots, setBrokenSnapshots] = useState<Record<string, boolean>>({})
  const [brokenVideos, setBrokenVideos] = useState<Record<string, boolean>>({})
  const [videoLoading, setVideoLoading] = useState<Record<string, boolean>>({})
  const [previewVideoError, setPreviewVideoError] = useState(false)

  const cameras = useCameras()
  const evidence = useEvidence({
    page,
    size: 8,
    search: search || undefined,
    cameraId: cameraId || undefined,
    dateFrom: dateFrom ? `${dateFrom}T00:00:00Z` : undefined,
    dateTo: dateTo ? `${dateTo}T23:59:59Z` : undefined,
  })

  const totalPages = useMemo(() => {
    const total = evidence.data?.total ?? 0
    const size = evidence.data?.size ?? 8
    return Math.max(1, Math.ceil(total / Math.max(1, size)))
  }, [evidence.data?.size, evidence.data?.total])

  const items = evidence.data?.items ?? []

  const handleDownload = (url: string, fallbackName: string) => {
    const link = document.createElement('a')
    link.href = url
    link.download = fallbackName
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    document.body.appendChild(link)
    link.click()
    link.remove()
  }

  const handleDelete = async (eventId: string) => {
    await evidenceService.delete(eventId)
    await evidence.refetch()
  }

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <CardTitle>Evidence</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-5">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-3 size-4 text-muted-foreground" />
            <Input
              className="pl-9"
              placeholder="Search camera, event type, label"
              value={search}
              onChange={(event) => {
                setPage(1)
                setSearch(event.target.value)
              }}
            />
          </div>
          <select
            className="h-10 rounded-md border border-border bg-background px-3 text-sm"
            value={cameraId}
            onChange={(event) => {
              setPage(1)
              setCameraId(event.target.value)
            }}
          >
            <option value="">All cameras</option>
            {(cameras.data ?? []).map((camera) => (
              <option key={camera.id} value={camera.id}>
                {camera.name}
              </option>
            ))}
          </select>
          <Input
            type="date"
            value={dateFrom}
            onChange={(event) => {
              setPage(1)
              setDateFrom(event.target.value)
            }}
          />
          <Input
            type="date"
            value={dateTo}
            onChange={(event) => {
              setPage(1)
              setDateTo(event.target.value)
            }}
          />
        </CardContent>
      </Card>

      {evidence.isLoading ? <p className="text-sm text-muted-foreground">Loading evidence...</p> : null}
      {evidence.isError ? <p className="text-sm text-destructive">Unable to load evidence from backend.</p> : null}

      {!evidence.isLoading && !evidence.isError && items.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            No evidence available for the selected filters.
          </CardContent>
        </Card>
      ) : null}

      {!evidence.isLoading && !evidence.isError && items.length > 0 ? (
        <div className="grid gap-4 lg:grid-cols-2">
          {items.map((item) => (
            <Card key={item.id}>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">{item.camera}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid gap-3 md:grid-cols-2">
                  <button
                    type="button"
                    className="group flex aspect-video items-center justify-center overflow-hidden rounded-md border border-border bg-muted/20"
                    onClick={() => item.snapshotUrl && !brokenSnapshots[item.id] && setPreview({ url: item.snapshotUrl, type: 'image', title: 'Snapshot Preview' })}
                  >
                    {item.snapshotUrl && !brokenSnapshots[item.id] ? (
                      <img
                        src={item.snapshotUrl}
                        alt="snapshot"
                        className="h-full w-full object-cover transition group-hover:scale-[1.02]"
                        onError={() => setBrokenSnapshots((current) => ({ ...current, [item.id]: true }))}
                      />
                    ) : (
                      <span className="text-xs text-muted-foreground">
                        <ImageIcon className="mr-2 inline size-4" /> Snapshot unavailable
                      </span>
                    )}
                  </button>
                  <button
                    type="button"
                    className="group flex aspect-video items-center justify-center overflow-hidden rounded-md border border-border bg-muted/20"
                    onClick={() => item.videoUrl && !brokenVideos[item.id] && setPreview({ url: item.videoUrl, type: 'video', title: 'Video Preview' })}
                  >
                    {item.videoUrl && !brokenVideos[item.id] ? (
                      <div className="relative h-full w-full">
                        <video
                          src={item.videoUrl}
                          className="h-full w-full object-cover"
                          muted
                          preload="metadata"
                          onLoadStart={() => setVideoLoading((current) => ({ ...current, [item.id]: true }))}
                          onLoadedData={() => setVideoLoading((current) => ({ ...current, [item.id]: false }))}
                          onError={() => {
                            setVideoLoading((current) => ({ ...current, [item.id]: false }))
                            setBrokenVideos((current) => ({ ...current, [item.id]: true }))
                          }}
                        />
                        {videoLoading[item.id] ? (
                          <span className="absolute inset-0 flex items-center justify-center bg-black/35 text-xs text-white">Loading video...</span>
                        ) : null}
                      </div>
                    ) : (
                      <span className="text-xs text-muted-foreground">
                        <Film className="mr-2 inline size-4" /> Video unavailable
                      </span>
                    )}
                  </button>
                </div>

                <div className="grid gap-x-4 gap-y-1 text-sm text-muted-foreground md:grid-cols-2">
                  <p>Timestamp: {new Date(item.timestamp).toLocaleString()}</p>
                  <p>Event: {item.eventType ?? item.rule}</p>
                  <p>Confidence: {typeof item.confidence === 'number' ? item.confidence.toFixed(2) : 'n/a'}</p>
                  <p>Label: {item.detectionLabel ?? 'n/a'}</p>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={!item.snapshotUrl}
                    onClick={() => item.snapshotUrl && handleDownload(item.snapshotUrl, `${item.camera}-snapshot.jpg`)}
                  >
                    <Download className="mr-2 size-4" /> Download Snapshot
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={!item.videoUrl}
                    onClick={() => item.videoUrl && handleDownload(item.videoUrl, `${item.camera}-clip.mp4`)}
                  >
                    <Download className="mr-2 size-4" /> Download Video
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => void handleDelete(item.eventId)}>
                    <Trash2 className="mr-2 size-4" /> Delete
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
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

      {preview ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4">
          <div className="relative w-full max-w-5xl rounded-md bg-background p-3">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-sm font-medium">{preview.title}</h3>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setPreview(null)
                  setPreviewVideoError(false)
                }}
              >
                <X className="mr-1 size-4" /> Close
              </Button>
            </div>
            {preview.type === 'image' ? (
              <img src={preview.url} alt="full preview" className="max-h-[80vh] w-full rounded-md object-contain" />
            ) : (
              <div>
                <video
                  src={preview.url}
                  controls
                  autoPlay
                  className="max-h-[80vh] w-full rounded-md object-contain"
                  onError={() => setPreviewVideoError(true)}
                />
                {previewVideoError ? (
                  <p className="mt-2 text-sm text-destructive">Unable to play this clip in browser. Download the video to inspect raw evidence.</p>
                ) : null}
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  )
}

