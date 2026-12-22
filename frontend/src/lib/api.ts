export type Employee = {
  id: number
  full_name: string
  email: string
  country: string
  department: string
  job_title: string
  currency: string
  salary: number
  salary_usd: number
}

export type EmployeeInput = Omit<Employee, 'id' | 'currency' | 'salary_usd'>

export type EmployeePage = {
  items: Employee[]
  total: number
  page: number
  page_size: number
}

export type Reference = {
  countries: { name: string; currency: string; usd_rate: number }[]
  departments: { name: string; job_titles: string[] }[]
  example_questions: string[]
}

type PayFigures = {
  median: number
  average: number
  minimum: number
  maximum: number
  total: number
}

export type PayStats = {
  name: string
  headcount: number
  usd: PayFigures | null
  currency: string | null
  local: PayFigures | null
}

export type SalaryBand = { label: string; minimum_usd: number; headcount: number }

export type Dimension = 'country' | 'department' | 'job_title'

export type AskReply = {
  understood: boolean
  answer: string
  read_as: string | null
  read_by: 'rules' | 'llm' | null
  table: { columns: string[]; rows: string[][] } | null
}

type ValidationDetail = { loc: (string | number)[]; msg: string }[]

export class ApiError extends Error {
  status: number
  /** Messages by form field, when the server rejected specific fields. */
  fields: Record<string, string>

  constructor(status: number, detail: string | ValidationDetail | undefined) {
    super(typeof detail === 'string' ? detail : 'The request was not accepted.')
    this.status = status
    this.fields = Array.isArray(detail)
      ? Object.fromEntries(
          detail.map(({ loc, msg }) => [loc.at(-1), msg.replace(/^Value error, /, '')]),
        )
      : {}
  }
}

async function request<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const payload = response.status === 204 ? undefined : await response.json().catch(() => ({}))
  if (!response.ok) throw new ApiError(response.status, payload.detail)
  return payload
}

export const api = {
  reference: () => request<Reference>('/reference'),
  employees: (params: URLSearchParams) => request<EmployeePage>(`/employees?${params}`),
  createEmployee: (data: EmployeeInput) => request<Employee>('/employees', 'POST', data),
  updateEmployee: (id: number, data: EmployeeInput) =>
    request<Employee>(`/employees/${id}`, 'PUT', data),
  deleteEmployee: (id: number) => request<void>(`/employees/${id}`, 'DELETE'),
  summary: (params: URLSearchParams) => request<PayStats>(`/analytics/summary?${params}`),
  breakdown: (dimension: Dimension, params: URLSearchParams) =>
    request<PayStats[]>(`/analytics/breakdown/${dimension}?${params}`),
  bands: (params: URLSearchParams) => request<SalaryBand[]>(`/analytics/bands?${params}`),
  ask: (question: string) => request<AskReply>('/ask', 'POST', { question }),
}
