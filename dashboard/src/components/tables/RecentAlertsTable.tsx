import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import type { AlertRecord } from '@/types/dashboard'
import { formatDateTime } from '@/utils/time'

export function RecentAlertsTable({ alerts }: { alerts: AlertRecord[] }) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Timestamp</TableHead>
          <TableHead>Camera</TableHead>
          <TableHead>Zone</TableHead>
          <TableHead>Rule</TableHead>
          <TableHead>Severity</TableHead>
          <TableHead>Status</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {alerts.map((alert) => (
          <TableRow key={alert.id}>
            <TableCell>{formatDateTime(alert.timestamp)}</TableCell>
            <TableCell>{alert.camera}</TableCell>
            <TableCell>{alert.zone}</TableCell>
            <TableCell>{alert.rule}</TableCell>
            <TableCell>
              <Badge
                variant={
                  alert.severity === 'critical' || alert.severity === 'high'
                    ? 'danger'
                    : alert.severity === 'medium'
                      ? 'warning'
                      : 'default'
                }
              >
                {alert.severity}
              </Badge>
            </TableCell>
            <TableCell className="capitalize">{alert.status}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}

