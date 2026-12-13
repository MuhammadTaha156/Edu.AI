import Notice from '../../components/ui/Notice'

/**
 * Shown whenever the backend reports `email_delivery: "log_only"`. In that mode no email leaves the server (the link
 * is only written to the server log), so the interface must not imply that one was sent.
 */
export default function EmailDeliveryNotice({ delivery }) {
  if (delivery !== 'log_only') return null
  return (
    <Notice tone="warning" title="Email delivery is not connected yet">
      This server is running with the log-only email provider, so no email has been delivered. In development the link
      appears in the backend log. A real email provider must be connected before this works for real users.
    </Notice>
  )
}
