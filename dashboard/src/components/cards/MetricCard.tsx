import { type LucideIcon } from 'lucide-react'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

interface MetricCardProps {
  label: string
  value: string | number
  icon: LucideIcon
  tone?: 'default' | 'success' | 'warning' | 'danger'
}

const toneClasses: Record<NonNullable<MetricCardProps['tone']>, string> = {
  default: 'text-primary',
  success: 'text-green-400',
  warning: 'text-amber-400',
  danger: 'text-red-400',
}

export function MetricCard({ label, value, icon: Icon, tone = 'default' }: MetricCardProps) {
  return (
    <Card className="border-border/80 bg-card/90">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-xs uppercase tracking-wide text-muted-foreground">{label}</CardTitle>
        <Icon className={`size-4 ${toneClasses[tone]}`} />
      </CardHeader>
      <CardContent>
        <div className="text-2xl font-semibold">{value}</div>
      </CardContent>
    </Card>
  )
}

