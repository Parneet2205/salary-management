import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Loaded } from '@/components/Loaded'
import { Card, CardContent } from '@/components/ui/card'
import { api } from '@/lib/api'
import { count, local, usd, usdShort } from '@/lib/format'

export function SummaryTiles({ filters }: { filters: URLSearchParams }) {
  const query = useQuery({
    queryKey: ['summary', filters.toString()],
    queryFn: () => api.summary(filters),
    placeholderData: keepPreviousData,
  })

  return (
    <Loaded query={query} skeletonClassName="h-28 w-full">
      {({ headcount, usd: dollars, currency, local: localPay }) => {
        if (!dollars) {
          return (
            <Card>
              <CardContent>No employees match these filters.</CardContent>
            </Card>
          )
        }
        const inLocal = (amount: number | undefined) =>
          currency && currency !== 'USD' && amount !== undefined
            ? local(amount, currency)
            : undefined
        return (
          <dl className="grid grid-cols-2 gap-4 lg:grid-cols-5">
            <Tile
              label="Median salary"
              value={usd(dollars.median)}
              note={inLocal(localPay?.median)}
              isLead
            />
            <Tile
              label="Average salary"
              value={usd(dollars.average)}
              note={inLocal(localPay?.average)}
            />
            <Tile
              label="Lowest to highest"
              value={`${usdShort(dollars.minimum)} – ${usdShort(dollars.maximum)}`}
            />
            <Tile label="Total payroll" value={usdShort(dollars.total)} note="per year" />
            <Tile label="Employees" value={count(headcount)} />
          </dl>
        )
      }}
    </Loaded>
  )
}

type TileProps = { label: string; value: string; note?: string; isLead?: boolean }

function Tile({ label, value, note, isLead }: TileProps) {
  return (
    <Card className={isLead ? 'col-span-2 lg:col-span-1' : undefined}>
      <CardContent>
        <dt className="text-muted-foreground">{label}</dt>
        <dd className={`mt-1 font-semibold tracking-tight ${isLead ? 'text-3xl' : 'text-xl'}`}>
          {value}
        </dd>
        {note && <dd className="mt-0.5 text-xs text-muted-foreground">{note}</dd>}
      </CardContent>
    </Card>
  )
}
