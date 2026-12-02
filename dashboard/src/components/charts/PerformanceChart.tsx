import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { PerformancePoint } from '@/types/dashboard'

export function PerformanceChart({ data }: { data: PerformancePoint[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Performance Trend</CardTitle>
      </CardHeader>
      <CardContent className="h-[320px] pt-3">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data}>
            <defs>
              <linearGradient id="fpsGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#00c8e0" stopOpacity={0.6} />
                <stop offset="100%" stopColor="#00c8e0" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#2e3445" />
            <XAxis dataKey="time" stroke="#98a4b8" />
            <YAxis stroke="#98a4b8" />
            <Tooltip />
            <Area type="monotone" dataKey="fps" stroke="#00c8e0" fill="url(#fpsGradient)" strokeWidth={2} />
          </AreaChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  )
}

