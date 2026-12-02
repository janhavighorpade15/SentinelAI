import { Search } from 'lucide-react'

import { Input } from '@/components/ui/input'
import type { CameraApiRecord } from '@/types/api'

export function CameraAssignmentPanel({
  cameras,
  query,
  onQueryChange,
}: {
  cameras: CameraApiRecord[]
  query: string
  onQueryChange: (query: string) => void
}) {
  return (
    <div className="space-y-2 rounded-lg border border-border bg-card/60 p-2">
      <div className="flex items-center gap-2">
        <Search className="size-4 text-muted-foreground" />
        <Input value={query} placeholder="Search camera" onChange={(event) => onQueryChange(event.target.value)} />
      </div>
      <div className="max-h-40 space-y-1 overflow-auto">
        {cameras.map((camera) => (
          <button
            key={camera.id}
            type="button"
            className="w-full rounded-md border border-border px-2 py-1 text-left text-xs hover:bg-muted/40"
            draggable
            onDragStart={(event) => event.dataTransfer.setData('text/plain', `camera:${camera.id}`)}
          >
            <p className="truncate font-medium">{camera.name}</p>
            <p className="truncate text-muted-foreground">{camera.location ?? 'Unknown location'}</p>
          </button>
        ))}
      </div>
    </div>
  )
}
