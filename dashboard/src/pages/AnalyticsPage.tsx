import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { PerformanceChart } from '@/components/charts/PerformanceChart'
import { usePerformance } from '@/hooks/useDashboardData'

export default function AnalyticsPage() {
  const perf = usePerformance()

  return (
    <Card>
      <CardHeader>
        <CardTitle>Analytics</CardTitle>
      </CardHeader>
      <CardContent>{perf.data ? <PerformanceChart data={perf.data} /> : null}</CardContent>
    </Card>
  )
}

