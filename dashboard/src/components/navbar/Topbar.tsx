import { Bell, CircleUserRound, Moon, Search, SunMedium, Wifi } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { useClock } from '@/hooks/useClock'

interface TopbarProps {
  darkMode: boolean
  onToggleTheme: () => void
}

export function Topbar({ darkMode, onToggleTheme }: TopbarProps) {
  const clock = useClock()

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-border bg-background/90 px-4 backdrop-blur lg:px-6">
      <div className="flex w-full max-w-xl items-center gap-2">
        <Search className="size-4 text-muted-foreground" />
        <Input placeholder="Search cameras, events, zones..." className="h-9" />
      </div>

      <div className="ml-4 flex items-center gap-3">
        <div className="hidden text-sm text-muted-foreground lg:block">{clock}</div>
        <Badge variant="success" className="hidden items-center gap-1 lg:inline-flex">
          <Wifi className="size-3" /> Backend Online
        </Badge>
        <button
          onClick={onToggleTheme}
          className="rounded-md border border-border p-2 text-muted-foreground hover:bg-muted hover:text-foreground"
          aria-label="toggle theme"
        >
          {darkMode ? <SunMedium className="size-4" /> : <Moon className="size-4" />}
        </button>
        <button className="rounded-md border border-border p-2 text-muted-foreground hover:bg-muted hover:text-foreground" aria-label="notifications">
          <Bell className="size-4" />
        </button>
        <div className="hidden items-center gap-2 rounded-md border border-border px-2 py-1 text-sm lg:flex">
          <CircleUserRound className="size-4" /> operator@sentinel.local
        </div>
      </div>
    </header>
  )
}

