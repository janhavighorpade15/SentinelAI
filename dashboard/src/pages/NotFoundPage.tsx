import { Link } from 'react-router-dom'

import { getButtonClassName } from '@/components/ui/button'

export default function NotFoundPage() {
  return (
    <div className="flex min-h-[70vh] flex-col items-center justify-center gap-4 text-center">
      <h1 className="text-5xl font-semibold">404</h1>
      <p className="text-muted-foreground">The requested route was not found.</p>
      <Link to="/dashboard" className={getButtonClassName({ variant: 'default' })}>
        Back to Dashboard
      </Link>
    </div>
  )
}

