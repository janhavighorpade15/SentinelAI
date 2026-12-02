import { motion } from 'framer-motion'

import { Badge } from '@/components/ui/badge'
import type { CameraLiveEvent } from '@/types/monitoring'
import { formatDateTime } from '@/utils/time'

function badgeVariantForSeverity(severity: CameraLiveEvent['severity']): 'danger' | 'warning' | 'default' {
  if (severity === 'critical' || severity === 'high') {
    return 'danger'
  }
  if (severity === 'medium') {
    return 'warning'
  }
  return 'default'
}

export function LiveEventFeed({
  events,
  onEventClick,
}: {
  events: CameraLiveEvent[]
  onEventClick: (event: CameraLiveEvent) => void
}) {
  return (
    <div className="flex h-[calc(100vh-220px)] flex-col rounded-lg border border-border bg-card/60">
      <div className="border-b border-border px-3 py-2">
        <h2 className="text-sm font-semibold">Live Event Feed</h2>
      </div>
      <div className="flex-1 space-y-2 overflow-auto p-2">
        {events.map((event, index) => (
          <motion.button
            key={`${event.id}-${index}`}
            type="button"
            className="w-full rounded-md border border-border bg-muted/20 p-2 text-left text-xs hover:bg-muted/40"
            onClick={() => onEventClick(event)}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            <div className="mb-1 flex items-center justify-between gap-2">
              <span className="font-medium">{event.camera}</span>
              <Badge variant={badgeVariantForSeverity(event.severity)}>{event.severity}</Badge>
            </div>
            <div className="text-muted-foreground">{formatDateTime(event.timestamp)}</div>
            <div className="mt-1">Rule: {event.rule}</div>
            <div className="text-muted-foreground">Zone: {event.zone}</div>
          </motion.button>
        ))}
        {events.length === 0 ? <p className="p-2 text-xs text-muted-foreground">No live events.</p> : null}
      </div>
    </div>
  )
}
