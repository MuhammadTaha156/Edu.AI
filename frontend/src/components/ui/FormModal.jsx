import { useId } from 'react'
import Button from './Button'
import Modal from './Modal'
import Notice from './Notice'

/** A modal containing one form, with Cancel and a submit button in the footer. */
export default function FormModal({ open, onClose, title, description, onSubmit, submitLabel = 'Save', busy = false, failure, size = 'md', children }) {
  const formId = useId()
  return (
    <Modal
      open={open}
      onClose={busy ? () => {} : onClose}
      title={title}
      description={description}
      size={size}
      footer={
        <>
          <Button variant="secondary" onClick={onClose} disabled={busy}>
            Cancel
          </Button>
          <Button type="submit" form={formId} loading={busy}>
            {submitLabel}
          </Button>
        </>
      }
    >
      <form
        id={formId}
        noValidate
        aria-label={title}
        className="space-y-space-md"
        onSubmit={(event) => {
          event.preventDefault()
          onSubmit()
        }}
      >
        {children}
        {failure ? <Notice tone="error">{failure}</Notice> : null}
      </form>
    </Modal>
  )
}
