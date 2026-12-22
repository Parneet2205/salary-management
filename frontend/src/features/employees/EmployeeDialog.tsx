import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type FormEvent } from 'react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Field, FieldDescription, FieldError, FieldLabel } from '@/components/ui/field'
import { Input } from '@/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { ApiError, api, type Employee, type EmployeeInput } from '@/lib/api'
import { count, usd } from '@/lib/format'
import { useReference } from '@/lib/useReference'

type FormValues = Record<keyof EmployeeInput, string>
type FormErrors = Partial<Record<keyof EmployeeInput | 'form', string>>

const FIELDS: (keyof EmployeeInput)[] = [
  'full_name',
  'email',
  'country',
  'department',
  'job_title',
  'salary',
]

const toFormValues = (employee: Employee | null): FormValues => ({
  full_name: employee?.full_name ?? '',
  email: employee?.email ?? '',
  country: employee?.country ?? '',
  department: employee?.department ?? '',
  job_title: employee?.job_title ?? '',
  salary: employee ? count(employee.salary) : '',
})

/** NaN unless the text is a whole number, with or without thousands separators. */
const toSalary = (text: string) => {
  const digits = text.replace(/[,\s]/g, '')
  return /^\d+$/.test(digits) ? Number(digits) : NaN
}

/** Checks worth doing before a round trip. The server checks everything again, and more. */
function findErrors(values: FormValues): FormErrors {
  const errors: FormErrors = {}
  for (const field of FIELDS) {
    if (!values[field].trim()) errors[field] = 'Required'
  }
  if (!errors.email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(values.email.trim())) {
    errors.email = 'Enter an email address, for example name@acme.com'
  }
  if (!errors.salary && Number.isNaN(toSalary(values.salary))) {
    errors.salary = 'Enter a whole number, for example 85,000'
  }
  return errors
}

type Props = { employee: Employee | null; onClose: () => void }

export function EmployeeDialog({ employee, onClose }: Props) {
  const [values, setValues] = useState(() => toFormValues(employee))
  const [errors, setErrors] = useState<FormErrors>({})
  const [currencyChanged, setCurrencyChanged] = useState(false)
  const formRef = useRef<HTMLFormElement>(null)
  const queryClient = useQueryClient()
  const { data: reference } = useReference()

  const country = reference?.countries.find(({ name }) => name === values.country)
  const titles =
    reference?.departments.find(({ name }) => name === values.department)?.job_titles ?? []
  const salary = toSalary(values.salary)

  const save = useMutation({
    mutationFn: (data: EmployeeInput) =>
      employee ? api.updateEmployee(employee.id, data) : api.createEmployee(data),
    onSuccess: (saved) => {
      toast.success(`${saved.full_name} was ${employee ? 'updated' : 'added'}`)
      queryClient.invalidateQueries()
      onClose()
    },
    onError: (error) => {
      if (!(error instanceof ApiError)) {
        showErrors({ form: 'Could not reach the server. Nothing was saved.' })
      } else if (error.status === 409) {
        showErrors({ email: error.message })
      } else {
        const hasFields = Object.keys(error.fields).length > 0
        showErrors(hasFields ? error.fields : { form: error.message })
      }
    },
  })

  function showErrors(next: FormErrors) {
    setErrors(next)
    const firstInvalid = FIELDS.find((field) => next[field])
    const input = firstInvalid && formRef.current?.elements.namedItem(firstInvalid)
    if (input instanceof HTMLElement) input.focus()
  }

  function change(changes: Partial<FormValues>) {
    setValues((current) => ({ ...current, ...changes }))
    const cleared = Object.fromEntries(Object.keys(changes).map((field) => [field, undefined]))
    setErrors((current) => ({ ...current, ...cleared, form: undefined }))
  }

  function changeCountry(name: string) {
    const next = reference?.countries.find((option) => option.name === name)
    // The same number in another currency is a different salary, so it must be entered again.
    if (country && next && next.currency !== country.currency && values.salary) {
      setCurrencyChanged(true)
      change({ country: name, salary: '' })
    } else {
      change({ country: name })
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    const found = findErrors(values)
    showErrors(found)
    if (Object.keys(found).length === 0) save.mutate({ ...values, salary })
  }

  const field = (name: keyof EmployeeInput) => ({
    id: name,
    name,
    value: values[name],
    'aria-invalid': Boolean(errors[name]),
    'aria-describedby': errors[name] ? `${name}-error` : undefined,
  })
  const errorFor = (name: keyof EmployeeInput) => (
    <FieldError id={`${name}-error`}>{errors[name]}</FieldError>
  )

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="max-h-[calc(100dvh-2rem)] overflow-y-auto sm:max-w-lg">
        <DialogHeader>
          <DialogTitle>{employee ? `Edit ${employee.full_name}` : 'Add employee'}</DialogTitle>
          <DialogDescription>
            {employee
              ? 'The new salary replaces the old one in the table and every insight.'
              : 'They will appear in the table and every insight straight away.'}
          </DialogDescription>
        </DialogHeader>
        <form ref={formRef} noValidate onSubmit={submit} className="contents">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field data-invalid={Boolean(errors.full_name)}>
              <FieldLabel htmlFor="full_name">Full name</FieldLabel>
              <Input
                {...field('full_name')}
                maxLength={100}
                autoComplete="off"
                onChange={(event) => change({ full_name: event.target.value })}
              />
              {errorFor('full_name')}
            </Field>
            <Field data-invalid={Boolean(errors.email)}>
              <FieldLabel htmlFor="email">Work email</FieldLabel>
              <Input
                {...field('email')}
                type="email"
                maxLength={254}
                autoComplete="off"
                onChange={(event) => change({ email: event.target.value })}
              />
              {errorFor('email')}
            </Field>
            <Field data-invalid={Boolean(errors.department)}>
              <FieldLabel htmlFor="department">Department</FieldLabel>
              <NativeSelect
                {...field('department')}
                className="w-full"
                onChange={(event) => change({ department: event.target.value, job_title: '' })}
              >
                <Options
                  placeholder="Choose a department"
                  options={reference?.departments.map(({ name }) => name) ?? []}
                />
              </NativeSelect>
              {errorFor('department')}
            </Field>
            <Field data-invalid={Boolean(errors.job_title)}>
              <FieldLabel htmlFor="job_title">Job title</FieldLabel>
              <NativeSelect
                {...field('job_title')}
                className="w-full"
                disabled={!values.department}
                onChange={(event) => change({ job_title: event.target.value })}
              >
                <Options
                  placeholder={values.department ? 'Choose a job title' : 'Department first'}
                  options={titles}
                />
              </NativeSelect>
              {errorFor('job_title')}
            </Field>
            <Field data-invalid={Boolean(errors.country)}>
              <FieldLabel htmlFor="country">Country</FieldLabel>
              <NativeSelect
                {...field('country')}
                className="w-full"
                onChange={(event) => changeCountry(event.target.value)}
              >
                <Options
                  placeholder="Choose a country"
                  options={reference?.countries.map(({ name }) => name) ?? []}
                />
              </NativeSelect>
              {errorFor('country')}
            </Field>
            <Field data-invalid={Boolean(errors.salary)}>
              <FieldLabel htmlFor="salary">
                Yearly salary{country && ` in ${country.currency}`}
              </FieldLabel>
              <Input
                {...field('salary')}
                inputMode="numeric"
                autoComplete="off"
                onChange={(event) => {
                  setCurrencyChanged(false)
                  change({ salary: event.target.value })
                }}
              />
              {errorFor('salary')}
              {!errors.salary && country && (
                <FieldDescription aria-live="polite">
                  {currencyChanged
                    ? `Currency is now ${country.currency}. Enter the salary again.`
                    : salary > 0 && `About ${usd(Math.round(salary * country.usd_rate))} a year`}
                </FieldDescription>
              )}
            </Field>
          </div>
          <FieldError>{errors.form}</FieldError>
          <DialogFooter>
            <Button type="button" variant="outline" size="lg" onClick={onClose}>
              Cancel
            </Button>
            <Button type="submit" size="lg" disabled={save.isPending}>
              {save.isPending ? 'Saving…' : employee ? 'Save changes' : 'Add employee'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

function Options({ placeholder, options }: { placeholder: string; options: string[] }) {
  return (
    <>
      <NativeSelectOption value="" disabled>
        {placeholder}
      </NativeSelectOption>
      {options.map((option) => (
        <NativeSelectOption key={option} value={option}>
          {option}
        </NativeSelectOption>
      ))}
    </>
  )
}
