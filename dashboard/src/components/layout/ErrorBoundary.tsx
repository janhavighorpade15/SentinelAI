import { Component, type ErrorInfo, type ReactNode } from 'react'

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
}

export class ErrorBoundary extends Component<Props, State> {
  public constructor(props: Props) {
    super(props)
    this.state = { hasError: false }
  }

  public static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  public componentDidCatch(error: Error, info: ErrorInfo): void {
    if (import.meta.env.DEV) {
      console.error('Dashboard render error:', error, info)
    }
  }

  public render(): ReactNode {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-background p-6">
          <div className="rounded-xl border border-border bg-card p-8 text-center">
            <h1 className="mb-2 text-xl font-semibold">Unexpected UI error</h1>
            <p className="text-muted-foreground">Please refresh the dashboard.</p>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
