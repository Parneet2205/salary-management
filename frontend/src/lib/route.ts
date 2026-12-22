import { useMemo, useSyncExternalStore } from 'react'

export type View = 'employees' | 'insights'

/*
 * The address bar holds the view and its filters, for example #/employees?country=India&page=2.
 * The query uses the API's own parameter names. This makes every view linkable, keeps the back
 * button working, and lets an insight link straight to the employees behind it.
 */
export function useRoute(): { view: View; params: URLSearchParams } {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash)
  return useMemo(() => {
    const [path, query] = hash.replace(/^#\/?/, '').split('?')
    return {
      view: path === 'insights' ? 'insights' : 'employees',
      params: new URLSearchParams(query),
    }
  }, [hash])
}

function subscribe(onChange: () => void) {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}

export function linkTo(view: View, params: URLSearchParams | Record<string, string> = {}) {
  const query = new URLSearchParams(params).toString()
  return `#/${view}${query && `?${query}`}`
}

/** Change some filters of the current view. An empty value removes the filter. */
export function updateParams(view: View, params: URLSearchParams, changes: Record<string, string>) {
  const next = new URLSearchParams(params)
  if (!('page' in changes)) next.delete('page')
  for (const [name, value] of Object.entries(changes)) {
    if (value) next.set(name, value)
    else next.delete(name)
  }
  window.location.replace(linkTo(view, next))
}

export function pickParams(params: URLSearchParams, names: string[]) {
  return new URLSearchParams([...params].filter(([name]) => names.includes(name)))
}
