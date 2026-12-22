import { useEffect, useState, type ComponentProps } from 'react'
import { Input } from '@/components/ui/input'

const DELAY_MS = 300

type Props = Omit<ComponentProps<typeof Input>, 'value' | 'onChange'> & {
  value: string
  onCommit: (value: string) => void
}

/** A text box that reports its value once typing pauses, not on every key. */
export function DebouncedInput({ value, onCommit, ...props }: Props) {
  const [draft, setDraft] = useState(value)
  const [committed, setCommitted] = useState(value)

  // The value changed from outside, for example with "Clear filters".
  if (value !== committed) {
    setCommitted(value)
    setDraft(value)
  }

  useEffect(() => {
    if (draft === committed) return
    const timer = setTimeout(() => {
      setCommitted(draft)
      onCommit(draft)
    }, DELAY_MS)
    return () => clearTimeout(timer)
  }, [draft, committed, onCommit])

  return <Input {...props} value={draft} onChange={(event) => setDraft(event.target.value)} />
}
