import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { hasAccessToken } from '@/services/auth/session'

export function RequireAuth() {
  const location = useLocation()
  if (!hasAccessToken()) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }
  return <Outlet />
}
