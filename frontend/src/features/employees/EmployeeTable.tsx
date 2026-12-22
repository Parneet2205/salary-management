import {
  ArrowDownIcon,
  ArrowUpIcon,
  ChevronsUpDownIcon,
  PencilIcon,
  Trash2Icon,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import type { Employee, EmployeePage } from '@/lib/api'
import { count, local, usd } from '@/lib/format'

type Props = {
  page: EmployeePage
  sort: string
  onSort: (sort: string) => void
  onPage: (page: number) => void
  onEdit: (employee: Employee) => void
  onDelete: (employee: Employee) => void
}

export function EmployeeTable({ page, sort, onSort, onPage, onEdit, onDelete }: Props) {
  if (page.total === 0) {
    return (
      <div className="rounded-xl bg-card p-12 text-center text-sm ring-1 ring-foreground/10">
        <p className="font-medium">No employees found</p>
        <p className="mt-1 text-muted-foreground">Try a different name or remove a filter.</p>
      </div>
    )
  }

  const first = (page.page - 1) * page.page_size + 1
  const last = first + page.items.length - 1

  return (
    <div className="overflow-hidden rounded-xl bg-card ring-1 ring-foreground/10">
      <Table>
        <TableHeader className="bg-muted/50">
          <TableRow className="hover:bg-transparent">
            <SortableHead column="full_name" sort={sort} onSort={onSort}>
              Name
            </SortableHead>
            <SortableHead column="country" sort={sort} onSort={onSort}>
              Country
            </SortableHead>
            <SortableHead column="department" sort={sort} onSort={onSort}>
              Department
            </SortableHead>
            <SortableHead column="job_title" sort={sort} onSort={onSort}>
              Job title
            </SortableHead>
            <TableHead className="text-right">Yearly salary</TableHead>
            <SortableHead column="salary_usd" sort={sort} onSort={onSort} align="right">
              In US dollars
            </SortableHead>
            <TableHead className="w-20">
              <span className="sr-only">Actions</span>
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {page.items.map((employee) => (
            <TableRow key={employee.id}>
              <TableCell className="pl-4">
                <div className="font-medium">{employee.full_name}</div>
                <div className="text-xs text-muted-foreground">{employee.email}</div>
              </TableCell>
              <TableCell>{employee.country}</TableCell>
              <TableCell>{employee.department}</TableCell>
              <TableCell>{employee.job_title}</TableCell>
              <TableCell className="text-right tabular-nums">
                {local(employee.salary, employee.currency)}
              </TableCell>
              <TableCell className="text-right font-medium tabular-nums">
                {usd(employee.salary_usd)}
              </TableCell>
              <TableCell className="pr-3 text-right">
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Edit ${employee.full_name}`}
                  onClick={() => onEdit(employee)}
                >
                  <PencilIcon />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Delete ${employee.full_name}`}
                  onClick={() => onDelete(employee)}
                >
                  <Trash2Icon />
                </Button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <nav
        aria-label="Pages"
        className="flex items-center justify-between gap-3 border-t px-4 py-3 text-sm"
      >
        <span className="text-muted-foreground tabular-nums">
          {count(first)}–{count(last)} of {count(page.total)}
        </span>
        <div className="flex gap-2">
          <Button
            variant="outline"
            disabled={page.page === 1}
            onClick={() => onPage(page.page - 1)}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            disabled={last >= page.total}
            onClick={() => onPage(page.page + 1)}
          >
            Next
          </Button>
        </div>
      </nav>
    </div>
  )
}

type SortableHeadProps = {
  column: string
  sort: string
  onSort: (sort: string) => void
  align?: 'left' | 'right'
  children: string
}

function SortableHead({ column, sort, onSort, align = 'left', children }: SortableHeadProps) {
  const isAscending = sort === column
  const isDescending = sort === `-${column}`
  const Icon = isAscending ? ArrowUpIcon : isDescending ? ArrowDownIcon : ChevronsUpDownIcon

  return (
    <TableHead
      aria-sort={isAscending ? 'ascending' : isDescending ? 'descending' : 'none'}
      className={align === 'right' ? 'text-right' : 'first:pl-4'}
    >
      <Button
        variant="ghost"
        className={align === 'right' ? '-mr-2.5' : '-ml-2.5'}
        onClick={() => onSort(isAscending ? `-${column}` : column)}
      >
        {children}
        <Icon aria-hidden className={isAscending || isDescending ? '' : 'opacity-40'} />
      </Button>
    </TableHead>
  )
}
