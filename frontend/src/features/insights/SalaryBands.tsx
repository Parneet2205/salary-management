import { keepPreviousData, useQuery } from '@tanstack/react-query'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  type TooltipContentProps,
} from 'recharts'
import { Loaded } from '@/components/Loaded'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { api, type SalaryBand } from '@/lib/api'
import { count } from '@/lib/format'
import { linkTo } from '@/lib/route'

const TICK = { fill: 'var(--muted-foreground)', fontSize: 12 }

export function SalaryBands({ filters }: { filters: URLSearchParams }) {
  const query = useQuery({
    queryKey: ['bands', filters.toString()],
    queryFn: () => api.bands(filters),
    placeholderData: keepPreviousData,
  })

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>Salary bands</h2>
        </CardTitle>
        <CardDescription>Number of employees in each band</CardDescription>
      </CardHeader>
      <CardContent>
        <Loaded query={query} skeletonClassName="h-64 w-full">
          {(bands) => {
            const total = bands.reduce((sum, band) => sum + band.headcount, 0)
            const rows = bands.map((band) => ({ ...band, share: share(band.headcount, total) }))
            return (
              <>
                <BandChart rows={rows} />
                <BandTable rows={rows} filters={filters} />
              </>
            )
          }}
        </Loaded>
      </CardContent>
    </Card>
  )
}

type BandRow = SalaryBand & { share: string }

const share = (headcount: number, total: number) =>
  total ? `${((headcount / total) * 100).toFixed(1)}%` : '0%'

function BandChart({ rows }: { rows: BandRow[] }) {
  return (
    <div className="overflow-x-auto">
      <div className="h-64 min-w-2xl">
        <ResponsiveContainer>
          <BarChart data={rows} margin={{ top: 8, right: 0, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis
              dataKey="label"
              interval={0}
              tick={TICK}
              tickLine={false}
              axisLine={{ stroke: 'var(--input)' }}
            />
            <YAxis
              width={44}
              allowDecimals={false}
              tick={TICK}
              tickLine={false}
              axisLine={false}
              tickFormatter={count}
            />
            <Tooltip content={BandTooltip} cursor={{ fill: 'var(--muted)' }} />
            <Bar
              dataKey="headcount"
              fill="var(--chart-1)"
              radius={[4, 4, 0, 0]}
              maxBarSize={24}
              isAnimationActive={false}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

function BandTooltip({ active, payload }: TooltipContentProps) {
  const band = payload[0]?.payload as BandRow | undefined
  if (!active || !band) return null
  return (
    <div className="rounded-lg bg-popover px-3 py-2 text-sm shadow-md ring-1 ring-foreground/10">
      <p className="text-muted-foreground">{band.label}</p>
      <p className="font-medium">
        {count(band.headcount)} employees ({band.share})
      </p>
    </div>
  )
}

function BandTable({ rows, filters }: { rows: BandRow[]; filters: URLSearchParams }) {
  return (
    <details className="mt-3">
      <summary className="w-fit cursor-pointer text-muted-foreground">Show as a table</summary>
      <Table className="mt-2 max-w-md">
        <TableHeader>
          <TableRow className="hover:bg-transparent">
            <TableHead className="pl-0">Band</TableHead>
            <TableHead className="text-right">Employees</TableHead>
            <TableHead className="text-right">Share</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody className="tabular-nums">
          {rows.map((band, index) => {
            const employees = new URLSearchParams(filters)
            employees.set('min_salary_usd', String(band.minimum_usd))
            const next = rows[index + 1]
            if (next) employees.set('max_salary_usd', String(next.minimum_usd - 1))
            return (
              <TableRow key={band.label}>
                <TableCell className="pl-0">
                  <a
                    href={linkTo('employees', employees)}
                    className="font-medium underline-offset-4 hover:underline"
                  >
                    {band.label}
                  </a>
                </TableCell>
                <TableCell className="text-right">{count(band.headcount)}</TableCell>
                <TableCell className="text-right">{band.share}</TableCell>
              </TableRow>
            )
          })}
        </TableBody>
      </Table>
    </details>
  )
}
