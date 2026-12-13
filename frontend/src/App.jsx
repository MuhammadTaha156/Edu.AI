import { RouterProvider } from 'react-router-dom'
import { router } from './app/router'
import ToastProvider from './components/ui/ToastProvider'
import AuthProvider from './features/auth/AuthProvider'

export default function App() {
  return (
    <AuthProvider>
      <ToastProvider>
        <RouterProvider router={router} />
      </ToastProvider>
    </AuthProvider>
  )
}
