import type { AlertRecord } from '@/types/dashboard'

import { RecentAlertsTable } from '@/components/tables/RecentAlertsTable'

export function EventsTablePlaceholder({ alerts }: { alerts: AlertRecord[] }) {
  return <RecentAlertsTable alerts={alerts} />
}

