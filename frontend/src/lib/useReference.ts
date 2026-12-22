import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'

/** Countries, departments and job titles. They change only with a release, so load them once. */
export function useReference() {
  return useQuery({ queryKey: ['reference'], queryFn: api.reference, staleTime: Infinity })
}
