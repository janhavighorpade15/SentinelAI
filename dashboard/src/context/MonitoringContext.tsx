import { type ReactNode, createContext, useContext, useEffect, useMemo, useState } from 'react'

import type { CameraLayoutMode, MonitoringPersistence } from '@/types/monitoring'

const STORAGE_KEY = 'sentinel.monitoring.layout.v1'

interface MonitoringContextValue {
  mode: CameraLayoutMode
  setMode: (mode: CameraLayoutMode) => void
  assignments: string[]
  assignCameraToSlot: (slotIndex: number, cameraId: string) => void
  swapSlots: (fromSlot: number, toSlot: number) => void
}

const MonitoringContext = createContext<MonitoringContextValue | undefined>(undefined)

function slotCountForMode(mode: CameraLayoutMode): number {
  if (mode === '1x1') {
    return 1
  }
  if (mode === '2x2') {
    return 4
  }
  if (mode === '3x3') {
    return 9
  }
  return 16
}

function readPersistence(): MonitoringPersistence {
  const value = localStorage.getItem(STORAGE_KEY)
  if (!value) {
    return { mode: '2x2', assignments: [] }
  }

  try {
    const parsed = JSON.parse(value) as MonitoringPersistence
    return {
      mode: parsed.mode ?? '2x2',
      assignments: Array.isArray(parsed.assignments) ? parsed.assignments : [],
    }
  } catch {
    return { mode: '2x2', assignments: [] }
  }
}

export function MonitoringProvider({ children }: { children: ReactNode }) {
  const initial = useMemo(() => readPersistence(), [])
  const [mode, setModeState] = useState<CameraLayoutMode>(initial.mode)
  const [assignments, setAssignments] = useState<string[]>(initial.assignments)

  const setMode = (nextMode: CameraLayoutMode) => {
    setModeState(nextMode)
    setAssignments((prev) => prev.slice(0, slotCountForMode(nextMode)))
  }

  useEffect(() => {
    const payload: MonitoringPersistence = {
      mode,
      assignments,
    }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(payload))
  }, [assignments, mode])

  const value = useMemo<MonitoringContextValue>(
    () => ({
      mode,
      setMode,
      assignments,
      assignCameraToSlot: (slotIndex: number, cameraId: string) => {
        setAssignments((prev) => {
          const next = [...prev]
          next[slotIndex] = cameraId
          return next
        })
      },
      swapSlots: (fromSlot: number, toSlot: number) => {
        setAssignments((prev) => {
          const next = [...prev]
          const temp = next[fromSlot]
          next[fromSlot] = next[toSlot]
          next[toSlot] = temp
          return next
        })
      },
    }),
    [assignments, mode],
  )

  return <MonitoringContext.Provider value={value}>{children}</MonitoringContext.Provider>
}

export function useMonitoringContext() {
  const context = useContext(MonitoringContext)
  if (!context) {
    throw new Error('useMonitoringContext must be used inside MonitoringProvider')
  }
  return context
}

export function getLayoutConfig(mode: CameraLayoutMode): { columns: number; slots: number } {
  if (mode === '1x1') {
    return { columns: 1, slots: 1 }
  }
  if (mode === '2x2') {
    return { columns: 2, slots: 4 }
  }
  if (mode === '3x3') {
    return { columns: 3, slots: 9 }
  }
  return { columns: 4, slots: 16 }
}
