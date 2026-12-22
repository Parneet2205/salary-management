import { OrgFilters } from '@/components/OrgFilters'
import { Button } from '@/components/ui/button'
import { linkTo, pickParams, updateParams } from '@/lib/route'
import { AskPanel } from './AskPanel'
import { Breakdown } from './Breakdown'
import { Earners } from './Earners'
import { SalaryBands } from './SalaryBands'
import { SummaryTiles } from './SummaryTiles'

const FILTER_NAMES = ['country', 'department', 'job_title']

export function InsightsPage({ params }: { params: URLSearchParams }) {
  const filters = pickParams(params, FILTER_NAMES)

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold tracking-tight">Pay insights</h1>
      <AskPanel />

      <section aria-label="Pay overview" className="space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <OrgFilters
            params={filters}
            onChange={(changes) => updateParams('insights', filters, changes)}
          />
          {filters.size > 0 && (
            <Button variant="ghost" asChild>
              <a href={linkTo('insights')}>Clear filters</a>
            </Button>
          )}
          <p className="text-sm text-muted-foreground sm:ml-auto">
            Yearly base salary in US dollars at fixed planning rates
          </p>
        </div>
        <SummaryTiles filters={filters} />
        <Breakdown filters={filters} />
        <SalaryBands filters={filters} />
        <div className="grid gap-4 lg:grid-cols-2">
          <Earners title="Highest paid" sort="-salary_usd" filters={filters} />
          <Earners title="Lowest paid" sort="salary_usd" filters={filters} />
        </div>
      </section>
    </div>
  )
}
