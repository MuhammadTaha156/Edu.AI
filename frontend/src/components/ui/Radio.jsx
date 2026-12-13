import { useId } from 'react'

export default function Radio({ label, className = '', id, ...rest }) {
  const autoId = useId()
  const inputId = id ?? autoId
  return (
    <label htmlFor={inputId} className={`inline-flex cursor-pointer items-center gap-space-sm ${className}`}>
      <input
        id={inputId}
        type="radio"
        className="h-4 w-4 cursor-pointer border-outline-variant accent-primary-container"
        {...rest}
      />
      <span className="text-body-sm text-on-surface-variant">{label}</span>
    </label>
  )
}
