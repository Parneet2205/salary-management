import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Loaded } from '@/components/Loaded'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { api, type Dimension, type PayStats } from '@/lib/api'
import { count, usd, usdShort } from '@/lib/format'
import { linkTo } from '@/lib/route'

const DIMENSIONS: { value: Dimension; label: string }[] = [
  { value: 'country', label: 'Country' },
  { value: 'department', label: 'Department' },
  { value: 'job_title', label: 'Job title' },
]

const LABEL_WIDTH = '4.5rem' // room beside the longest bar, so no bar is squeezed out of scale

export function Breakdown({ filters }: { filters: URLSearchParams }) {
  const [dimension, setDimension] = useState<Dimension>('country')
  const query = useQuery({
    queryKey: ['breakdown', dimension, filters.toString()],
    queryFn: async () => ({ dimension, groups: await api.breakdown(dimension, filters) }),
    placeholderData: keepPreviousData,
  })

  return (
    <Card>
      <CardHeader className="max-sm:flex max-sm:flex-col">
        <CardTitle>
          <h2>Who earns what</h2>
        </CardTitle>
        <CardDescription>Highest median first. Choose a name to see the employees.</CardDescription>
        <CardAction role="group" aria-label="Compare by" className="flex gap-1">
          {DIMENSIONS.map(({ value, label }) => (
            <Button
              key={value}
              variant={value === dimension ? 'secondary' : 'ghost'}
              aria-pressed={value === dimension}
              onClick={() => setDimension(value)}
            >
              {label}
            </Button>
          ))}
        </CardAction>
      </CardHeader>
      <CardContent>
        <Loaded query={query} skeletonClassName="h-80 w-full">
          {({ dimension: shown, groups }) =>
            groups.length ? (
              <BreakdownTable dimension={shown} groups={groups} filters={filters} />
            ) : (
              'No employees match these filters.'
            )
          }
        </Loaded>
      </CardContent>
    </Card>
  )
}

type TableProps = { dimension: Dimension; groups: PayStats[]; filters: URLSearchParams }

function BreakdownTable({ dimension, groups, filters }: TableProps) {
  const highestMedian = Math.max(...groups.map((group) => group.usd?.median ?? 0))
  const label = DIMENSIONS.find(({ value }) => value === dimension)?.label

  return (
    <Table>
      <TableHeader>
        <TableRow className="hover:bg-transparent">
          <TableHead className="pl-0">{label}</TableHead>
          <TableHead>Median salary</TableHead>
          <TableHead className="text-right">Average</TableHead>
          <TableHead className="text-right">Lowest</TableHead>
          <TableHead className="text-right">Highest</TableHead>
          <TableHead className="text-right">Employees</TableHead>
          <TableHead className="pr-0 text-right">Total payroll</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody className="tabular-nums">
        {groups.map(({ name, headcount, usd: pay }) => {
          if (!pay) return null
          const employees = new URLSearchParams(filters)
          employees.set(dimension, name)
          employees.set('sort', '-salary_usd')
          return (
            <TableRow key={name}>
              <TableCell className="pl-0">
                <a
                  href={linkTo('employees', employees)}
                  className="font-medium underline-offset-4 hover:underline"
                >
                  {name}
                </a>
              </TableCell>
              <TableCell className="w-2/5 min-w-48">
                <div className="flex items-center gap-2">
                  <div
                    aria-hidden
                    className="h-3.5 shrink-0 rounded-r bg-chart-1"
                    style={{
                      width: `calc((100% - ${LABEL_WIDTH}) * ${pay.median / highestMedian})`,
                    }}
                  />
                  {usd(pay.median)}
                </div>
              </TableCell>
              <TableCell className="text-right">{usd(pay.average)}</TableCell>
              <TableCell className="text-right">{usd(pay.minimum)}</TableCell>
              <TableCell className="text-right">{usd(pay.maximum)}</TableCell>
              <TableCell className="text-right">{count(headcount)}</TableCell>
              <TableCell className="pr-0 text-right">{usdShort(pay.total)}</TableCell>
            </TableRow>
          )
        })}
      </TableBody>
    </Table>
  )
}
