import { lazy, Suspense } from 'react'
import { Skeleton } from '@/components/ui/skeleton'
import { Toaster } from '@/components/ui/sonner'
import { EmployeesPage } from '@/features/employees/EmployeesPage'
import { linkTo, useRoute, type View } from '@/lib/route'

// The chart library is large, so it loads only when the insights are opened.
const InsightsPage = lazy(() =>
  import('@/features/insights/InsightsPage').then((module) => ({ default: module.InsightsPage })),
)

const VIEWS: { view: View; label: string }[] = [
  { view: 'employees', label: 'Employees' },
  { view: 'insights', label: 'Insights' },
]

export default function App() {
  const { view, params } = useRoute()

  return (
    <div className="min-h-dvh">
      <header className="border-b bg-card">
        <div className="mx-auto flex h-14 max-w-7xl items-center gap-6 px-4 sm:px-6">
          <span className="font-semibold tracking-tight">ACME Salaries</span>
          <nav aria-label="Main" className="flex h-full gap-4 text-sm">
            {VIEWS.map((item) => (
              <a
                key={item.view}
                href={linkTo(item.view)}
                aria-current={item.view === view ? 'page' : undefined}
                className="flex h-full items-center border-b-2 border-transparent px-1 text-muted-foreground hover:text-foreground aria-[current=page]:border-primary aria-[current=page]:font-medium aria-[current=page]:text-foreground"
              >
                {item.label}
              </a>
            ))}
          </nav>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        <Suspense fallback={<Skeleton className="h-96 w-full" />}>
          {view === 'insights' ? (
            <InsightsPage params={params} />
          ) : (
            <EmployeesPage params={params} />
          )}
        </Suspense>
      </main>
      <Toaster />
    </div>
  )
}
