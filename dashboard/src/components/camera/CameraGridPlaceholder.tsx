import { LayoutGrid } from 'lucide-react'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export function CameraGridPlaceholder({ mode }: { mode: string }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
      {Array.from({ length: 8 }).map((_, index) => (
        <Card key={index}>
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm">
              <LayoutGrid className="size-4 text-primary" /> Camera Feed {index + 1}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex aspect-video items-center justify-center rounded-md border border-dashed border-border text-xs text-muted-foreground">
              Stream Placeholder ({mode})
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

