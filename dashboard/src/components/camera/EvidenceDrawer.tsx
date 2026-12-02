import { AnimatePresence, motion } from 'framer-motion'
import { Film, Image as ImageIcon, X } from 'lucide-react'

import { Button } from '@/components/ui/button'
import type { CameraLiveEvent } from '@/types/monitoring'
import { formatDateTime } from '@/utils/time'

export function EvidenceDrawer({
  event,
  onClose,
}: {
  event: CameraLiveEvent | null
  onClose: () => void
}) {
  return (
    <AnimatePresence>
      {event ? (
        <>
          <motion.div
            className="fixed inset-0 z-40 bg-black/45"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
          />
          <motion.aside
            className="fixed right-0 top-0 z-50 h-full w-full max-w-md border-l border-border bg-background p-4"
            initial={{ x: 420 }}
            animate={{ x: 0 }}
            exit={{ x: 420 }}
            transition={{ type: 'tween', duration: 0.2 }}
          >
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-lg font-semibold">Evidence</h3>
              <Button size="icon" variant="ghost" onClick={onClose}>
                <X className="size-4" />
              </Button>
            </div>

            <div className="grid gap-4">
              <div className="rounded-md border border-dashed border-border p-3 text-sm text-muted-foreground">
                <ImageIcon className="mr-2 inline size-4" /> Snapshot unavailable from current endpoint
              </div>
              <div className="rounded-md border border-dashed border-border p-3 text-sm text-muted-foreground">
                <Film className="mr-2 inline size-4" /> Video unavailable from current endpoint
              </div>
              <div className="space-y-1 rounded-md border border-border bg-card/40 p-3 text-sm">
                <p>Track ID: N/A</p>
                <p>Camera: {event.camera}</p>
                <p>Rule: {event.rule}</p>
                <p>Zone: {event.zone}</p>
                <p>Time: {formatDateTime(event.timestamp)}</p>
                <p>Severity: {event.severity}</p>
              </div>
            </div>
          </motion.aside>
        </>
      ) : null}
    </AnimatePresence>
  )
}
