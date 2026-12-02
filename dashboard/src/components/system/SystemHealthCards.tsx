import { Activity, Cpu, Database, HeartPulse, RotateCw, Server, Workflow } from 'lucide-react'

import { MetricCard } from '@/components/cards/MetricCard'
import type { SystemHealth } from '@/types/dashboard'

export function SystemHealthCards({ data }: { data: SystemHealth | undefined }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      <MetricCard label="CPU" value={`${data?.cpuUsage ?? 0}%`} icon={Cpu} />
      <MetricCard label="RAM" value={`${data?.ramUsage ?? 0}%`} icon={Activity} />
      <MetricCard label="GPU" value={`${data?.gpuUsage ?? 0}%`} icon={Workflow} />
      <MetricCard label="Backend" value={(data?.backend ?? 'offline').toUpperCase()} icon={Server} />
      <MetricCard label="AI Engine" value={(data?.aiEngine ?? 'offline').toUpperCase()} icon={Database} />
      <MetricCard label="Database" value={(data?.database ?? 'offline').toUpperCase()} icon={Database} />
      <MetricCard label="Heartbeat" value={(data?.heartbeat ?? 'critical').toUpperCase()} icon={HeartPulse} />
      <MetricCard label="Retry Queue" value={data?.retryQueue ?? 0} icon={RotateCw} />
    </div>
  )
}

