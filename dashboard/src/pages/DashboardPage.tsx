import { Activity, Camera, Cpu, Database, Gauge, HardDrive, Radar, Server, ShieldCheck } from 'lucide-react'

import { PerformanceChart } from '@/components/charts/PerformanceChart'
import { MetricCard } from '@/components/cards/MetricCard'
import { PageSkeleton } from '@/components/layout/PageSkeleton'
import { RecentAlertsTable } from '@/components/tables/RecentAlertsTable'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { useAlerts, useCameras, useDashboard, useEvidence, usePerformance } from '@/hooks/useDashboardData'

export default function DashboardPage() {
  const metrics = useDashboard()
  const cameras = useCameras()
  const alerts = useAlerts()
  const evidence = useEvidence({ page: 1, size: 1 })
  const perf = usePerformance()

  if (metrics.isLoading || cameras.isLoading || alerts.isLoading || evidence.isLoading || perf.isLoading) {
    return <PageSkeleton />
  }

  const data = metrics.data
  if (!data) {
    return <div>Unable to load dashboard data.</div>
  }

  const activeAlerts = (alerts.data ?? []).filter((item) => item.status === 'open').length
  const criticalAlerts = (alerts.data ?? []).filter((item) => item.severity === 'critical').length
  const evidenceCreated = evidence.data?.total ?? 0

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Enterprise CCTV Dashboard</h1>
        <p className="text-sm text-muted-foreground">Operational overview for SentinelAI facilities.</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
        <MetricCard label="Active Alerts" value={activeAlerts} icon={Radar} tone="warning" />
        <MetricCard label="Critical Alerts" value={criticalAlerts} icon={ShieldCheck} tone="danger" />
        <MetricCard label="Today's Events" value={data.todaysAlerts} icon={Activity} />
        <MetricCard label="Evidence Created" value={evidenceCreated} icon={HardDrive} />
        <MetricCard label="AI FPS" value={data.currentFps.toFixed(1)} icon={Gauge} />
        <MetricCard label="Online Cameras" value={data.onlineCameras} icon={Camera} tone="success" />
        <MetricCard label="Total Cameras" value={data.totalCameras} icon={Camera} />
        <MetricCard label="Online Cameras" value={data.onlineCameras} icon={Activity} tone="success" />
        <MetricCard label="Offline Cameras" value={data.offlineCameras} icon={ShieldCheck} tone="danger" />
        <MetricCard label="Today's Alerts" value={data.todaysAlerts} icon={Radar} tone="warning" />
        <MetricCard label="Current FPS" value={data.currentFps.toFixed(1)} icon={Gauge} />
        <MetricCard label="CPU Usage" value={`${data.cpuUsage}%`} icon={Cpu} />
        <MetricCard label="RAM Usage" value={`${data.ramUsage}%`} icon={HardDrive} />
        <MetricCard label="Backend Status" value={data.backendStatus.toUpperCase()} icon={Server} tone="success" />
        <MetricCard label="GPU Status" value={data.gpuStatus.toUpperCase()} icon={Database} />
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Card className="xl:col-span-8">
          <CardHeader>
            <CardTitle>Recent Alerts</CardTitle>
          </CardHeader>
          <CardContent>
            <RecentAlertsTable alerts={alerts.data ?? []} />
          </CardContent>
        </Card>

        <Card className="xl:col-span-4">
          <CardHeader>
            <CardTitle>Recent Cameras</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {(cameras.data ?? []).slice(0, 6).map((cam) => (
              <div key={cam.id} className="rounded-md border border-border bg-muted/30 p-3 text-sm">
                <div className="font-medium">{cam.name}</div>
                <div className="text-muted-foreground">{cam.location}</div>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <div className="xl:col-span-8">
          <PerformanceChart data={perf.data ?? []} />
        </div>
        <Card className="xl:col-span-4">
          <CardHeader>
            <CardTitle>System Status</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-sm">
            <p>Backend: operational</p>
            <p>AI Engine: synchronized</p>
            <p>Database: replicated</p>
            <p>Retry Queue: nominal</p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

