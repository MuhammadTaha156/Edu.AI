import { useContext } from 'react'
import { ToastContext } from './toastContext'

/** push({ title, message?, tone: 'success' | 'info' | 'error' }) shows a toast for about 4 seconds. */
export function useToast() {
  const ctx = useContext(ToastContext)
  if (!ctx) throw new Error('useToast must be used inside <ToastProvider>')
  return ctx
}
