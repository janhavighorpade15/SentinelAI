import { useEffect, useState } from 'react'

import { formatClock } from '@/utils/time'

export function useClock(): string {
  const [clock, setClock] = useState<string>(() => formatClock(new Date()))

  useEffect(() => {
    const timer = window.setInterval(() => setClock(formatClock(new Date())), 1000)
    return () => window.clearInterval(timer)
  }, [])

  return clock
}
