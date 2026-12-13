import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import * as settingsApi from '../../api/settings'
import PageHeader from '../../components/layout/PageHeader'
import Badge from '../../components/ui/Badge'
import Button from '../../components/ui/Button'
import Card, { CardHeader } from '../../components/ui/Card'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import Select from '../../components/ui/Select'
import Skeleton from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/useToast'
import { useAuth } from '../../hooks/useAuth'
import { ROLES } from '../../lib/constants'
import { friendlyError } from '../../lib/errors'
import { formatDate, formatDateTime } from '../structure/utils'
import { GROUP_ORDER, GROUPS, toBody, toFormValues, validateGroup, weightTotal } from './settingsForm'

function useSettings() {
  const [state, setState] = useState({ data: null, error: null, revision: 0 })
  useEffect(() => {
    let live = true
    settingsApi
      .getSettings()
      .then((data) => live && setState((s) => ({ ...s, data, error: null })))
      .catch((error) => live && setState((s) => ({ ...s, error })))
    return () => {
      live = false
    }
  }, [state.revision])
  const reload = useCallback(() => setState((s) => ({ ...s, error: null, revision: s.revision + 1 })), [])
  const replace = useCallback((data) => setState((s) => ({ ...s, data, error: null })), [])
  return { ...state, reload, replace }
}

/** Map server validation details ("risk_policy.weights.model") to the group's fields; anything else is a group message. */
function serverErrors(group, error) {
  const errors = {}
  let problem = ''
  const paths = new Set(GROUPS[group].fields.map((f) => f.path))
  for (const d of error?.code === 'VALIDATION_ERROR' ? (error.details ?? []) : []) {
    const rest = (d.field ?? '').startsWith(`${group}.`) ? d.field.slice(group.length + 1) : ''
    if (paths.has(rest) && !errors[rest]) errors[rest] = d.message
    else if (!problem) problem = d.message.replace(/^Value error, /, '')
  }
  if (!problem && !Object.keys(errors).length) problem = friendlyError(error)
  return { errors, problem }
}

function GroupCard({ group, data, onSaved, extra }) {
  const toast = useToast()
  const config = GROUPS[group]
  const [values, setValues] = useState(() => toFormValues(group, data))
  const [errors, setErrors] = useState({})
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  const initial = toFormValues(group, data)
  const dirty = Object.keys(values).some((k) => values[k] !== initial[k])

  async function submit(event) {
    event.preventDefault()
    const checked = validateGroup(group, values)
    setErrors(checked.errors)
    setProblem(checked.problem)
    if (Object.keys(checked.errors).length || checked.problem) return
    setBusy(true)
    try {
      const saved = await settingsApi.updateSettings({ [group]: toBody(values) })
      toast.push({ title: `${config.title} saved`, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const mapped = serverErrors(group, error)
      setErrors(mapped.errors)
      setProblem(mapped.problem)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card>
      <CardHeader title={config.title} subtitle={config.subtitle} action={extra} />
      <form noValidate onSubmit={submit} aria-label={config.title} className="space-y-space-md">
        <div className="grid gap-space-md sm:grid-cols-2">
          {config.fields.map((f) =>
            f.options ? (
              <Select key={f.path} label={`${f.label} (${f.suffix})`} value={values[f.path]} options={f.options} error={errors[f.path]}
                onChange={(e) => setValues((v) => ({ ...v, [f.path]: e.target.value }))} />
            ) : (
              <Input key={f.path} label={`${f.label} (${f.suffix})`} type="number" inputMode="decimal" min={f.min} max={f.max} step={f.step}
                value={values[f.path]} error={errors[f.path]} hint={f.hint}
                onChange={(e) => setValues((v) => ({ ...v, [f.path]: e.target.value }))} />
            ),
          )}
        </div>
        {group === 'risk_policy' ? (
          <p className="text-body-sm text-on-surface-variant">
            Component points add up to <span className="tabular font-medium text-on-surface">{weightTotal(values)}</span> of 100.
          </p>
        ) : null}
        {problem ? <Notice tone="error">{problem}</Notice> : null}
        <div className="flex flex-wrap items-center gap-space-sm">
          <Button type="submit" loading={busy} disabled={!dirty}>Save</Button>
          {dirty ? (
            <Button variant="secondary" disabled={busy} onClick={() => { setValues(initial); setErrors({}); setProblem('') }}>Discard changes</Button>
          ) : null}
        </div>
      </form>
    </Card>
  )
}

function CurrentTerm({ term, isAdmin }) {
  return (
    <Card>
      <CardHeader title="Current academic term" />
      {term ? (
        <p className="text-body-md text-on-surface">
          <span className="font-medium">{term.label}</span>{' '}
          <span className="text-on-surface-variant">({formatDate(term.start_date)} to {formatDate(term.end_date)})</span>
        </p>
      ) : (
        <p className="text-body-md text-on-surface-variant">No term is marked as current.</p>
      )}
      {isAdmin ? (
        <p className="mt-space-xs text-body-sm text-on-surface-variant">
          Set the current term under <Link className="text-primary underline" to="/classes?tab=terms">Classes → Academic terms</Link>.
        </p>
      ) : null}
    </Card>
  )
}

/** Institution time zone (IANA). It decides what "today" is for attendance, exam dates, enrollment and entry windows. */
function InstitutionCard({ data, onSaved }) {
  const toast = useToast()
  const current = data.institution?.timezone ?? ''
  const [zones] = useState(() => (typeof Intl.supportedValuesOf === 'function' ? Intl.supportedValuesOf('timeZone') : []))
  const [value, setValue] = useState(current || '')
  const [problem, setProblem] = useState('')
  const [busy, setBusy] = useState(false)
  const options = [{ value: '', label: 'Not set' }, ...(zones.includes(current) || !current ? [] : [{ value: current, label: current }]),
    ...zones.map((z) => ({ value: z, label: z }))]

  async function submit(event) {
    event.preventDefault()
    setProblem('')
    if (!value) {
      setProblem('Choose a time zone.')
      return
    }
    setBusy(true)
    try {
      const saved = await settingsApi.updateSettings({ institution: { timezone: value } })
      toast.push({ title: 'Time zone saved', message: value, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const detail = error?.code === 'VALIDATION_ERROR' ? error.details?.[0]?.message?.replace(/^Value error, /, '') : null
      setProblem(detail || friendlyError(error))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card>
      <CardHeader title="Institution" subtitle="The institution's time zone decides what “today” is: future dates, entry windows for study hours and participation, and enrollment dates." />
      <form noValidate onSubmit={submit} aria-label="Institution" className="space-y-space-md">
        <Select label="Time zone" value={value} onChange={(e) => setValue(e.target.value)} options={options}
          hint={current ? `Currently ${current}.` : 'Not set: any date that is today somewhere in the world is accepted.'} />
        {problem ? <Notice tone="error">{problem}</Notice> : null}
        <Button type="submit" loading={busy} disabled={!value || value === current}>Save</Button>
      </form>
    </Card>
  )
}

function AdminSettings({ data, replace }) {
  return (
    <div className="space-y-space-lg">
      <div className="flex flex-wrap items-center gap-space-sm text-body-sm text-on-surface-variant">
        {data.is_default ? (
          <Badge>Default values: nothing saved yet</Badge>
        ) : (
          <span>Last saved {formatDateTime(data.updated_at)}{data.updated_by ? ` by ${data.updated_by.full_name}` : ''}.</span>
        )}
      </div>
      <Notice tone="info" title="Prediction model">
        {data.model.note}
      </Notice>
      {data.warnings.map((w) => (
        <Notice key={w} tone="warning">{w}</Notice>
      ))}
      <CurrentTerm term={data.current_term} isAdmin />
      <InstitutionCard key={data.institution?.timezone ?? 'unset'} data={data} onSaved={replace} />
      {GROUP_ORDER.map((group) => (
        <GroupCard key={`${group}:${JSON.stringify(data[group])}`} group={group} data={data[group]} onSaved={replace}
          extra={group === 'risk_policy' ? <Badge variant="primary">Version {data.risk_policy.version}</Badge> : null} />
      ))}
      <p className="text-body-sm text-on-surface-variant">
        Participation is recorded as a whole number from {data.participation_range.min} to {data.participation_range.max} and is not configurable.
      </p>
    </div>
  )
}

function Value({ label, children }) {
  return (
    <div>
      <dt className="text-label-md text-on-surface-variant">{label}</dt>
      <dd className="tabular text-title-md text-on-surface">{children}</dd>
    </div>
  )
}

function PublicSettings({ data }) {
  return (
    <div className="space-y-space-lg">
      <CurrentTerm term={data.current_term} />
      <Card>
        <CardHeader title="Institution thresholds" subtitle="Set by your administrator." />
        <dl className="grid gap-space-md sm:grid-cols-2 lg:grid-cols-4">
          <Value label="At Risk below">{data.category_thresholds.at_risk_below}%</Value>
          <Value label="Good from">{data.category_thresholds.good_from}%</Value>
          <Value label="Attendance threshold">{data.attendance.threshold}%</Value>
          <Value label="Attendance target">{data.attendance.target}%</Value>
        </dl>
      </Card>
      <Card>
        <CardHeader title="Your account" />
        <div className="flex flex-wrap gap-space-sm">
          <Button as={Link} to="/profile" variant="secondary">Profile settings</Button>
          <Button as={Link} to="/change-password" variant="secondary">Change password</Button>
        </div>
      </Card>
    </div>
  )
}

/** Settings (implementation_plan.md Phase 4, D-04). Administrators edit; teachers and students read the thresholds. */
export default function SettingsPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === ROLES.ADMIN
  const { data, error, reload, replace } = useSettings()

  return (
    <div className="max-w-4xl">
      <PageHeader
        description={
          isAdmin
            ? 'Thresholds and the risk policy used across the system. Each group is saved separately and every change is recorded in the audit log.'
            : 'The thresholds your institution uses, and links to your own account settings.'
        }
      />
      {error ? (
        <Notice tone="error" title="Could not load settings">
          {friendlyError(error)}{' '}
          <button type="button" className="text-primary underline" onClick={reload}>Try again</button>
        </Notice>
      ) : null}
      {!data && !error ? <Skeleton className="h-64 w-full" /> : null}
      {data ? (isAdmin && data.risk_policy ? <AdminSettings data={data} replace={replace} /> : <PublicSettings data={data} />) : null}
    </div>
  )
}
