import { useState } from 'react'
import * as recordsApi from '../../api/records'
import FormModal from '../../components/ui/FormModal'
import Input from '../../components/ui/Input'
import { useToast } from '../../components/ui/useToast'
import { fieldErrors, friendlyError } from '../../lib/errors'
import { num } from '../records/format'

/** Administrator correction of one engagement value (D-03). The reason and the old value go to the audit log. */
export default function CorrectEngagementDialog({ record, label, unit, onClose, onSaved }) {
  const toast = useToast()
  const [value, setValue] = useState(String(record.value))
  const [reason, setReason] = useState('')
  const [errors, setErrors] = useState({})
  const [failure, setFailure] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit() {
    const found = {}
    const n = Number(value)
    if (value.trim() === '' || !Number.isFinite(n) || n < 0) found.value = 'Enter a number of 0 or more.'
    if (reason.trim().length < 3) found.reason = 'Give a short reason (at least 3 characters).'
    setErrors(found)
    setFailure('')
    if (Object.keys(found).length) return
    setBusy(true)
    try {
      const saved = await recordsApi.correctEngagement(record.id, { value: n, reason: reason.trim() })
      toast.push({ title: 'Value corrected', message: `${label}: ${num(saved.value)} ${unit}`, tone: 'success' })
      onSaved(saved)
    } catch (error) {
      const mapped = fieldErrors(error)
      if (Object.keys(mapped).length) setErrors(mapped)
      else setFailure(friendlyError(error))
      setBusy(false)
    }
  }

  return (
    <FormModal open onClose={onClose} title="Correct value" description={`${label}. Current value ${num(record.value)} ${unit}.`} onSubmit={submit}
      busy={busy} failure={failure} submitLabel="Save correction" size="sm">
      <Input label={`New value (${unit})`} type="number" inputMode="decimal" min="0" value={value} onChange={(e) => setValue(e.target.value)} error={errors.value} />
      <Input label="Reason" value={reason} onChange={(e) => setReason(e.target.value)} error={errors.reason} hint="Recorded in the audit log with the old value." />
    </FormModal>
  )
}
