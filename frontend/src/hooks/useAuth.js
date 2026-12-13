import { useContext } from 'react'
import { AuthContext } from '../features/auth/authContext'

/** Current auth state. In Phase 2 this is backed by the preview stub (see features/auth/AuthProvider.jsx). */
export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>')
  return ctx
}
