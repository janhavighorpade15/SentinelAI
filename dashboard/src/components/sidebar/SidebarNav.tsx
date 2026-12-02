import { motion } from 'framer-motion'
import {
  Activity,
  Camera,
  ChartLine,
  ClipboardList,
  FileImage,
  LayoutDashboard,
  LogOut,
  Settings,
  ShieldCheck,
} from 'lucide-react'
import { NavLink, useNavigate } from 'react-router-dom'

import { clearSessionTokens } from '@/services/auth/session'
import { cn } from '@/utils/cn'

interface SidebarNavProps {
  collapsed: boolean
}

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/cameras', label: 'Live Cameras', icon: Camera },
  { to: '/events', label: 'Events', icon: ClipboardList },
  { to: '/evidence', label: 'Evidence', icon: FileImage },
  { to: '/analytics', label: 'Analytics', icon: ChartLine },
  { to: '/system', label: 'System Health', icon: Activity },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export function SidebarNav({ collapsed }: SidebarNavProps) {
  const navigate = useNavigate()

  return (
    <div className="flex h-full flex-col gap-6">
      <div className="flex h-14 items-center gap-3 px-3">
        <ShieldCheck className="size-7 text-primary" />
        {!collapsed && <span className="text-lg font-semibold tracking-wide">SentinelAI</span>}
      </div>

      <nav className="flex-1 space-y-1 px-2">
        {navItems.map((item, index) => {
          const Icon = item.icon
          return (
            <motion.div
              key={item.to}
              initial={{ opacity: 0, x: -6 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: index * 0.03 }}
            >
              <NavLink
                to={item.to}
                className={({ isActive }) =>
                  cn(
                    'flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors',
                    isActive ? 'bg-primary/20 text-primary' : 'text-muted-foreground hover:bg-muted hover:text-foreground',
                  )
                }
              >
                <Icon className="size-4" />
                {!collapsed && <span>{item.label}</span>}
              </NavLink>
            </motion.div>
          )
        })}
      </nav>

      <button
        className="m-2 mt-auto flex items-center gap-3 rounded-md border border-border px-3 py-2 text-sm text-muted-foreground hover:bg-muted hover:text-foreground"
        onClick={() => {
          clearSessionTokens()
          navigate('/login', { replace: true })
        }}
      >
        <LogOut className="size-4" />
        {!collapsed && 'Logout'}
      </button>
    </div>
  )
}

