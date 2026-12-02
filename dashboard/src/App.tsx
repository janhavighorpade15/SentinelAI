import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Suspense, lazy } from 'react'
import { BrowserRouter as Router, Navigate, Route, Routes } from 'react-router-dom'

import { RequireAuth } from '@/components/auth/RequireAuth'
import { AppLayout } from '@/components/layout/AppLayout'
import { ErrorBoundary } from '@/components/layout/ErrorBoundary'
import { PageSkeleton } from '@/components/layout/PageSkeleton'

const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const CamerasPage = lazy(() => import('@/pages/CamerasPage'))
const EventsPage = lazy(() => import('@/pages/EventsPage'))
const EvidencePage = lazy(() => import('@/pages/EvidencePage'))
const AnalyticsPage = lazy(() => import('@/pages/AnalyticsPage'))
const SystemPage = lazy(() => import('@/pages/SystemPage'))
const SettingsPage = lazy(() => import('@/pages/SettingsPage'))
const LoginPage = lazy(() => import('@/pages/LoginPage'))
const NotFoundPage = lazy(() => import('@/pages/NotFoundPage'))

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
})

export default function App() {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <Router>
          <Suspense fallback={<PageSkeleton />}>
            <Routes>
              <Route path="/" element={<Navigate to="/dashboard" replace />} />
              <Route path="/login" element={<LoginPage />} />

              <Route element={<RequireAuth />}>
                <Route element={<AppLayout />}>
                  <Route path="/dashboard" element={<DashboardPage />} />
                  <Route path="/cameras" element={<CamerasPage />} />
                  <Route path="/events" element={<EventsPage />} />
                  <Route path="/evidence" element={<EvidencePage />} />
                  <Route path="/analytics" element={<AnalyticsPage />} />
                  <Route path="/system" element={<SystemPage />} />
                  <Route path="/settings" element={<SettingsPage />} />
                </Route>
              </Route>

              <Route path="/not-found" element={<NotFoundPage />} />
              <Route path="*" element={<Navigate to="/not-found" replace />} />
            </Routes>
          </Suspense>
        </Router>
      </QueryClientProvider>
    </ErrorBoundary>
  )
}

