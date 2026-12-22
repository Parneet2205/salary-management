import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'

type Props<T> = {
  query: UseQueryResult<T>
  skeletonClassName: string
  children: (data: T) => ReactNode
}

/** Show a skeleton, an error with a retry, or the data. Old data stays, dimmed, while new loads. */
export function Loaded<T>({ query, skeletonClassName, children }: Props<T>) {
  if (query.isError) {
    return (
      <div role="alert" className="flex flex-wrap items-center gap-3 p-4 text-sm">
        <span>Could not load this. {query.error.message}</span>
        <Button variant="outline" size="sm" onClick={() => query.refetch()}>
          Try again
        </Button>
      </div>
    )
  }
  if (query.data === undefined) return <Skeleton className={skeletonClassName} />
  return (
    <div className={query.isPlaceholderData ? 'opacity-50 transition-opacity' : undefined}>
      {children(query.data)}
    </div>
  )
}
