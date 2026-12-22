import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { PlusIcon, SearchIcon } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { DebouncedInput } from '@/components/DebouncedInput'
import { Loaded } from '@/components/Loaded'
import { OrgFilters } from '@/components/OrgFilters'
import { Button } from '@/components/ui/button'
import { api, type Employee } from '@/lib/api'
import { count } from '@/lib/format'
import { linkTo, updateParams } from '@/lib/route'
import { DeleteEmployeeDialog } from './DeleteEmployeeDialog'
import { EmployeeDialog } from './EmployeeDialog'
import { EmployeeTable } from './EmployeeTable'

const MAX_SALARY_DIGITS = 9 // the API's limit is 1,000,000,000

const toWholeNumber = (text: string) => text.replace(/\D/g, '').slice(0, MAX_SALARY_DIGITS)

const describeTotal = (total: number, isFiltered: boolean) =>
  isFiltered
    ? `${count(total)} ${total === 1 ? 'matches' : 'match'} your filters`
    : `${count(total)} ${total === 1 ? 'person' : 'people'}`

export function EmployeesPage({ params }: { params: URLSearchParams }) {
  const [editing, setEditing] = useState<Employee | 'new' | null>(null)
  const [deleting, setDeleting] = useState<Employee | null>(null)
  const query = useQuery({
    queryKey: ['employees', params.toString()],
    queryFn: () => api.employees(params),
    placeholderData: keepPreviousData,
  })

  const update = useCallback(
    (changes: Record<string, string>) => updateParams('employees', params, changes),
    [params],
  )
  const setSearch = useCallback((q: string) => update({ q }), [update])
  const setMinimum = useCallback(
    (value: string) => update({ min_salary_usd: toWholeNumber(value) }),
    [update],
  )
  const setMaximum = useCallback(
    (value: string) => update({ max_salary_usd: toWholeNumber(value) }),
    [update],
  )

  // Deleting the only row on the last page leaves the page empty. Step back to the new last page.
  const { data, isPlaceholderData } = query
  const lastPage = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1
  const isPastTheEnd = data !== undefined && !isPlaceholderData && data.page > lastPage
  useEffect(() => {
    if (isPastTheEnd) update({ page: String(lastPage) })
  }, [isPastTheEnd, lastPage, update])

  const isFiltered = [...params.keys()].some((name) => name !== 'page' && name !== 'sort')

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Employees</h1>
          <p className="text-sm text-muted-foreground" aria-live="polite">
            {data ? describeTotal(data.total, isFiltered) : ' '}
          </p>
        </div>
        <Button size="lg" onClick={() => setEditing('new')}>
          <PlusIcon /> Add employee
        </Button>
      </div>

      <div className="flex flex-wrap items-center gap-2" role="search">
        <div className="relative w-full sm:w-64">
          <SearchIcon
            aria-hidden
            className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground"
          />
          <DebouncedInput
            type="search"
            aria-label="Search by name or email"
            placeholder="Search name or email"
            className="bg-card pl-8"
            maxLength={100}
            value={params.get('q') ?? ''}
            onCommit={setSearch}
          />
        </div>
        <OrgFilters params={params} onChange={update} />
        <div className="flex w-full items-center gap-2 sm:w-auto">
          <DebouncedInput
            inputMode="numeric"
            aria-label="Lowest salary in US dollars"
            placeholder="Min $"
            className="bg-card sm:w-24"
            value={params.get('min_salary_usd') ?? ''}
            onCommit={setMinimum}
          />
          <span className="text-sm text-muted-foreground">to</span>
          <DebouncedInput
            inputMode="numeric"
            aria-label="Highest salary in US dollars"
            placeholder="Max $"
            className="bg-card sm:w-24"
            value={params.get('max_salary_usd') ?? ''}
            onCommit={setMaximum}
          />
        </div>
        {isFiltered && (
          <Button variant="ghost" asChild>
            <a href={linkTo('employees')}>Clear filters</a>
          </Button>
        )}
      </div>

      <Loaded query={query} skeletonClassName="h-[36rem] w-full">
        {(page) => (
          <EmployeeTable
            page={page}
            sort={params.get('sort') ?? 'full_name'}
            onSort={(sort) => update({ sort })}
            onPage={(number) => update({ page: String(number) })}
            onEdit={setEditing}
            onDelete={setDeleting}
          />
        )}
      </Loaded>

      {editing && (
        <EmployeeDialog
          employee={editing === 'new' ? null : editing}
          onClose={() => setEditing(null)}
        />
      )}
      {deleting && <DeleteEmployeeDialog employee={deleting} onClose={() => setDeleting(null)} />}
    </div>
  )
}
