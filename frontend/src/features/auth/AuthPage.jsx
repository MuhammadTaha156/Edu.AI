import { useNavigate } from 'react-router-dom'
import Tabs, { TabPanel } from '../../components/ui/Tabs'
import AuthLayout from './AuthLayout'
import RegisterForm from './RegisterForm'
import SignInForm from './SignInForm'

const TABS = [
  { id: 'signin', label: 'Sign In' },
  { id: 'register', label: 'Register' },
]

/** Sign In / Register on one page (Stitch "Sign In & Registration"). The tab mirrors the URL (/login, /register). */
export default function AuthPage({ mode = 'signin' }) {
  const navigate = useNavigate()
  return (
    <AuthLayout>
      <Tabs
        tabs={TABS}
        value={mode}
        idPrefix="auth"
        label="Authentication mode"
        className="mb-space-lg"
        onChange={(id) => navigate(id === 'register' ? '/register' : '/login', { replace: true })}
      />
      <TabPanel idPrefix="auth" tab="signin" active={mode === 'signin'}>
        <SignInForm />
      </TabPanel>
      <TabPanel idPrefix="auth" tab="register" active={mode === 'register'}>
        <RegisterForm />
      </TabPanel>
    </AuthLayout>
  )
}
