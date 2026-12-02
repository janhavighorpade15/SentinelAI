import { type ReactNode, useMemo, useRef, useState } from 'react'

import { cn } from '@/utils/cn'

interface CameraGridProps {
  columns: number
  slots: number
  className?: string
  renderSlot: (slotIndex: number, isVisible: boolean) => ReactNode
}

const TILE_HEIGHT = 268
const OVERSCAN_ROWS = 1

export function CameraGrid({ columns, slots, className, renderSlot }: CameraGridProps) {
  const containerRef = useRef<HTMLDivElement | null>(null)
  const [scrollTop, setScrollTop] = useState(0)
  const [viewportHeight, setViewportHeight] = useState(800)

  const rows = useMemo(() => Math.max(1, Math.ceil(slots / columns)), [columns, slots])

  const visibleRange = useMemo(() => {
    const startRow = Math.max(0, Math.floor(scrollTop / TILE_HEIGHT) - OVERSCAN_ROWS)
    const endRow = Math.min(rows - 1, Math.ceil((scrollTop + viewportHeight) / TILE_HEIGHT) + OVERSCAN_ROWS)

    const startIndex = startRow * columns
    const endIndex = Math.min(slots, (endRow + 1) * columns)

    return {
      startRow,
      endRow,
      startIndex,
      endIndex,
      topSpacerHeight: startRow * TILE_HEIGHT,
      bottomSpacerHeight: Math.max(0, (rows - endRow - 1) * TILE_HEIGHT),
    }
  }, [columns, rows, scrollTop, slots, viewportHeight])

  const visibleSlots = useMemo(
    () => Array.from({ length: visibleRange.endIndex - visibleRange.startIndex }, (_, idx) => visibleRange.startIndex + idx),
    [visibleRange.endIndex, visibleRange.startIndex],
  )

  return (
    <div
      ref={containerRef}
      className={cn('h-[calc(100vh-220px)] overflow-auto rounded-lg border border-border bg-card/40 p-2', className)}
      onScroll={(event) => {
        const element = event.currentTarget
        setScrollTop(element.scrollTop)
        setViewportHeight(element.clientHeight)
      }}
    >
      <div style={{ height: visibleRange.topSpacerHeight }} />
      <div
        className="grid gap-2"
        style={{
          gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))`,
        }}
      >
        {visibleSlots.map((slotIndex) => (
          <div key={slotIndex} className="min-h-[250px]">
            {renderSlot(slotIndex, true)}
          </div>
        ))}
      </div>
      <div style={{ height: visibleRange.bottomSpacerHeight }} />
    </div>
  )
}
