import { AnimatePresence, motion } from 'framer-motion'
import { Menu } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'

import { Topbar } from '@/components/navbar/Topbar'
import { SidebarNav } from '@/components/sidebar/SidebarNav'

export function AppLayout() {
  const [collapsed, setCollapsed] = useState(false)
  const [darkMode, setDarkMode] = useState(true)
  const location = useLocation()

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode)
  }, [darkMode])

  return (
    <div className="grid min-h-screen grid-cols-[260px_1fr] bg-background text-foreground transition-[grid-template-columns] duration-300" style={{ gridTemplateColumns: collapsed ? '78px 1fr' : '260px 1fr' }}>
      <aside className="border-r border-border bg-card/60">
        <div className="flex h-16 items-center justify-end px-2">
          <button onClick={() => setCollapsed((prev) => !prev)} className="rounded-md p-2 text-muted-foreground hover:bg-muted hover:text-foreground">
            <Menu className="size-4" />
          </button>
        </div>
        <SidebarNav collapsed={collapsed} />
      </aside>

      <div className="flex min-h-screen flex-col">
        <Topbar darkMode={darkMode} onToggleTheme={() => setDarkMode((prev) => !prev)} />
        <div className="border-b border-border bg-muted/30 px-6 py-2 text-xs text-muted-foreground">
          Notification Area: No active critical notices.
        </div>
        <main className="flex-1 p-4 lg:p-6">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -8 }}
              transition={{ duration: 0.2 }}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
        <footer className="border-t border-border px-6 py-3 text-xs text-muted-foreground">
          Status Footer: All services synchronized | Build 2026.07 Enterprise Preview
        </footer>
      </div>
    </div>
  )
}

