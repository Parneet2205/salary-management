import { NativeSelect, NativeSelectOption } from '@/components/ui/native-select'
import { useReference } from '@/lib/useReference'

type Props = {
  params: URLSearchParams
  onChange: (changes: Record<string, string>) => void
}

/** Country, department and job title, shared by the table and the insights. */
export function OrgFilters({ params, onChange }: Props) {
  const { data } = useReference()
  const department = params.get('department') ?? ''
  const departments = data?.departments ?? []
  const titles = departments
    .filter(({ name }) => !department || name === department)
    .flatMap(({ job_titles }) => job_titles)

  return (
    <>
      <FilterSelect
        label="Country"
        all="All countries"
        value={params.get('country') ?? ''}
        options={data?.countries.map(({ name }) => name) ?? []}
        onChange={(country) => onChange({ country })}
      />
      <FilterSelect
        label="Department"
        all="All departments"
        value={department}
        options={departments.map(({ name }) => name)}
        // The chosen title may not exist in the new department.
        onChange={(value) => onChange({ department: value, job_title: '' })}
      />
      <FilterSelect
        label="Job title"
        all="All job titles"
        value={params.get('job_title') ?? ''}
        options={titles}
        onChange={(job_title) => onChange({ job_title })}
      />
    </>
  )
}

type FilterSelectProps = {
  label: string
  all: string
  value: string
  options: string[]
  onChange: (value: string) => void
}

function FilterSelect({ label, all, value, options, onChange }: FilterSelectProps) {
  return (
    <NativeSelect
      aria-label={label}
      className="w-full bg-card sm:w-44"
      value={value}
      onChange={(event) => onChange(event.target.value)}
    >
      <NativeSelectOption value="">{all}</NativeSelectOption>
      {options.map((option) => (
        <NativeSelectOption key={option} value={option}>
          {option}
        </NativeSelectOption>
      ))}
    </NativeSelect>
  )
}
