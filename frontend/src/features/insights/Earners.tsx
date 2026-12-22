import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Loaded } from '@/components/Loaded'
import { Card, CardAction, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '@/lib/api'
import { local, usd } from '@/lib/format'
import { linkTo } from '@/lib/route'

const SHOWN = '5'

type Props = {
  title: string
  sort: 'salary_usd' | '-salary_usd'
  filters: URLSearchParams
}

export function Earners({ title, sort, filters }: Props) {
  const params = new URLSearchParams(filters)
  params.set('sort', sort)
  const query = useQuery({
    queryKey: ['earners', params.toString()],
    queryFn: () => api.employees(new URLSearchParams([...params, ['page_size', SHOWN]])),
    placeholderData: keepPreviousData,
  })

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <h2>{title}</h2>
        </CardTitle>
        <CardAction>
          <a
            href={linkTo('employees', params)}
            className="text-sm text-muted-foreground underline-offset-4 hover:underline"
          >
            See all
          </a>
        </CardAction>
      </CardHeader>
      <CardContent>
        <Loaded query={query} skeletonClassName="h-56 w-full">
          {({ items }) => (
            <ol className="divide-y">
              {items.length === 0 && <li>No employees match these filters.</li>}
              {items.map((employee) => (
                <li key={employee.id} className="flex justify-between gap-4 py-2">
                  <div className="min-w-0">
                    <p className="truncate font-medium">{employee.full_name}</p>
                    <p className="truncate text-xs text-muted-foreground">
                      {employee.job_title}, {employee.country}
                    </p>
                  </div>
                  <div className="shrink-0 text-right tabular-nums">
                    <p className="font-medium">{usd(employee.salary_usd)}</p>
                    {employee.currency !== 'USD' && (
                      <p className="text-xs text-muted-foreground">
                        {local(employee.salary, employee.currency)}
                      </p>
                    )}
                  </div>
                </li>
              ))}
            </ol>
          )}
        </Loaded>
      </CardContent>
    </Card>
  )
}
