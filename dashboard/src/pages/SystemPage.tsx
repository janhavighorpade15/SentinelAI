import { SystemHealthCards } from '@/components/system/SystemHealthCards'
import { useSystemHealth } from '@/hooks/useDashboardData'

export default function SystemPage() {
  const health = useSystemHealth()
  const data = health.data

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">System Health</h1>
      {health.isLoading ? <p className="text-sm text-muted-foreground">Loading system health...</p> : null}
      {health.isError ? <p className="text-sm text-destructive">Unable to load system health from backend.</p> : null}
      <SystemHealthCards data={data} />
    </div>
  )
}

