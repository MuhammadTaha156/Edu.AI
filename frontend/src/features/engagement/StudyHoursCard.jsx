import { useState } from 'react'
import * as recordsApi from '../../api/records'
import Button from '../../components/ui/Button'
import Card, { CardHeader } from '../../components/ui/Card'
import Input from '../../components/ui/Input'
import Notice from '../../components/ui/Notice'
import Select from '../../components/ui/Select'
import Skeleton from '../../components/ui/Skeleton'
import { useToast } from '../../components/ui/useToast'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { addDays, mondayOf, num } from '../records/format'
import { useLoad } from '../records/useLoad'
import { formatDate } from '../structure/utils'

const CONFIRM_ABOVE = 60

function weekLabel(monday) {
  return `${formatDate(monday)} – ${formatDate(addDays(monday, 6))}`
}

/**
 * "Log study hours" (decision D-03; design addition for the Student Dashboard).
 * One value per ISO week (Monday to Sunday), for this week or last week, 0 to 80 in steps of 0.5.
 * Values above 60 ask for confirmation. The server enforces every rule again.
 */
export default function StudyHoursCard() {
  const toast = useToast()
  const [thisWeek] = useState(() => mondayOf())
  const history = useLoad(() => recordsApi.getStudyHours('me'), ['study-hours'])
  const [week, setWeek] = useState(thisWeek)
  const [hours, setHours] = useState('')
  const [confirming, setConfirming] = useState(false)
  const [error, setError] = useState('')
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)
  const rules = history.data?.rules ?? { study_hours_max: 80, study_hours_step: 0.5 }
  const weeks = [thisWeek, addDays(thisWeek, -7)]
  const existing = history.data?.items.find((i) => i.period_start === week)

  function check() {
    const raw = hours.trim()
    const value = Number(raw)
    if (raw === '' || !Number.isFinite(value)) return 'Enter the number of hours.'
    if (value < 0 || value > rules.study_hours_max) return `Enter between 0 and ${num(rules.study_hours_max)} hours.`
    if (Math.abs(value / rules.study_hours_step - Math.round(value / rules.study_hours_step)) > 1e-9) return `Use steps of ${num(rules.study_hours_step)} hours, for example 7.5.`
    return ''
  }

  async function submit(event, confirmed = false) {
    event?.preventDefault()
    const problem = check()
    setError(problem)
    setFailure('')
    if (problem) return
    if (Number(hours) > CONFIRM_ABOVE && !confirmed) {
      setConfirming(true)
      return
    }
    setConfirming(false)
    setBusy(true)
    try {
      const saved = await recordsApi.reportStudyHours({ period_start: week, hours: Number(hours) })
      toast.push({ title: saved.outcome === 'updated' ? 'Study hours updated' : 'Study hours saved', message: `${num(saved.value)} h for ${weekLabel(week)}`, tone: 'success' })
      setHours('')
      history.reload()
    } catch (err) {
      const mapped = fieldErrors(err)
      setFailure(mapped.hours || mapped.period_start || friendlyError(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card>
      <CardHeader title="Log study hours" subtitle="Hours you studied outside class in a week (Monday to Sunday). You can report this week or last week." />
      <form noValidate aria-label="Log study hours" onSubmit={submit} className="grid items-start gap-space-md sm:grid-cols-[1fr_10rem_auto]">
        <Select label="Week" value={week} onChange={(e) => { setWeek(e.target.value); setConfirming(false) }}
          options={weeks.map((w, i) => ({ value: w, label: `${i === 0 ? 'This week' : 'Last week'} (${weekLabel(w)})` }))} />
        <Input label="Hours" type="number" inputMode="decimal" min="0" max={rules.study_hours_max} step={rules.study_hours_step} value={hours}
          onChange={(e) => { setHours(e.target.value); setConfirming(false) }} error={error}
          hint={existing ? `Saved: ${num(existing.value)} h` : `0 to ${num(rules.study_hours_max)}`} />
        <div className="sm:pt-6"><Button type="submit" loading={busy}>{existing ? 'Update' : 'Save'}</Button></div>
      </form>
      {confirming ? (
        <Notice tone="warning" title="Please confirm" className="mt-space-md">
          {num(Number(hours))} hours is more than {CONFIRM_ABOVE} hours in one week. Is that right?{' '}
          <button type="button" className="text-primary underline" onClick={() => submit(null, true)}>Yes, save it</button>
        </Notice>
      ) : null}
      {failure ? <Notice tone="error" className="mt-space-md">{failure}</Notice> : null}
      <div className="mt-space-lg">
        <h3 className="mb-space-xs text-label-lg text-on-surface">Weekly history</h3>
        {history.error ? (
          <Notice tone="error">{history.error.status === 404 ? 'Your account is not linked to a student record yet.' : friendlyError(history.error)}</Notice>
        ) : history.loading ? <Skeleton className="h-16 w-full" /> : history.data.items.length ? (
          <ul className="divide-y divide-outline-variant rounded-lg border border-outline-variant">
            {history.data.items.slice(0, 8).map((i) => (
              <li key={i.id} className="flex items-center justify-between px-space-sm py-2 text-body-md">
                <span>{weekLabel(i.period_start)}</span>
                <span className="tabular">{num(i.value)} h{i.source === 'admin_correction' ? <span className="ml-1 text-body-sm text-on-surface-variant">(corrected)</span> : null}</span>
              </li>
            ))}
          </ul>
        ) : <p className="text-body-sm text-on-surface-variant">Nothing reported yet.</p>}
      </div>
      <p className="mt-space-md text-body-sm text-on-surface-variant">Older weeks can only be corrected by an administrator.</p>
    </Card>
  )
}
