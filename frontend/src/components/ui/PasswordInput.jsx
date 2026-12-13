import { useState } from 'react'
import Icon from './Icon'
import Input from './Input'

/** Password field with a show/hide toggle (the Stitch login screen has one). */
export default function PasswordInput(props) {
  const [visible, setVisible] = useState(false)
  return (
    <Input
      {...props}
      type={visible ? 'text' : 'password'}
      rightSlot={
        <button
          type="button"
          aria-label={visible ? 'Hide password' : 'Show password'}
          aria-pressed={visible}
          onClick={() => setVisible((v) => !v)}
          className="flex h-7 w-7 items-center justify-center rounded-lg text-on-surface-variant hover:text-on-surface"
        >
          <Icon name={visible ? 'visibility_off' : 'visibility'} size={18} />
        </button>
      }
    />
  )
}
