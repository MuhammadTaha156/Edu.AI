import { useId } from 'react'

/** 16 px checkbox with an inline label. Native input, indigo accent. */
export default function Checkbox({ label, className = '', id, ...rest }) {
  const autoId = useId()
  const inputId = id ?? autoId
  return (
    <label htmlFor={inputId} className={`inline-flex cursor-pointer items-center gap-space-sm ${className}`}>
      <input
        id={inputId}
        type="checkbox"
        className="h-4 w-4 cursor-pointer rounded-sm border-outline-variant accent-primary-container"
        {...rest}
      />
      <span className="text-body-sm text-on-surface-variant">{label}</span>
    </label>
  )
}
