import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, KeyRound, ShieldAlert, ShieldPlus, UserCheck } from 'lucide-react'
import { roleHomePath, useAuth } from '../context/AuthContext'
import { DEMO_ACCOUNTS } from '../lib/demoData'

export default function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('dispatcher')
  const [password, setPassword] = useState('ResQ@123')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const user = await login(username, password)
      navigate(roleHomePath(user.role), { replace: true })
    } catch (err) {
      setError(err.message || 'Unable to sign in. Check backend server and credentials.')
    } finally {
      setSubmitting(false)
    }
  }

  const quickLogin = async (demoUser) => {
    setUsername(demoUser.username)
    setPassword('ResQ@123')
    setError('')
    setSubmitting(true)
    try {
      const user = await login(demoUser.username, 'ResQ@123')
      navigate(roleHomePath(user.role), { replace: true })
    } catch (err) {
      setError(err.message || 'Sign-in failed')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="login-shell">
      <div className="login-card">
        <div className="login-brand">
          <div className="brand-mark">
            <ShieldPlus size={22} strokeWidth={2.3} />
          </div>
          <div>
            <div className="brand-name dark">
              ResQ<span>Corridor</span>
            </div>
            <div className="brand-caption">INTELLIGENT EMERGENCY RESPONSE COORDINATION</div>
          </div>
        </div>

        <div className="login-intro">
          <h1>Role-based Operations Sign In</h1>
          <p>
            Dispatcher-assisted coordination platform connecting ambulance services, traffic police
            checkpoints, and hospitals alongside existing 108 / 112 call workflows.
          </p>
        </div>

        <div className="prototype-banner">
          <ShieldAlert size={17} />
          <span>
            <strong>Prototype disclaimer:</strong> Uses illustrative Vijayawada demonstration data.
            Not connected to live 108 / 112 emergency systems.
          </span>
        </div>

        {error && <div className="error-banner">{error}</div>}

        <form onSubmit={handleSubmit} className="login-form">
          <label>
            Username
            <input
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter username (e.g. dispatcher)"
              autoComplete="username"
            />
          </label>
          <label>
            Password
            <input
              required
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              autoComplete="current-password"
            />
          </label>
          <button className="primary-button full-button" type="submit" disabled={submitting}>
            <KeyRound size={16} />
            {submitting ? 'Signing in...' : 'Sign in to workspace'}
            <ArrowRight size={16} />
          </button>
        </form>

        <div className="demo-accounts-box">
          <div className="eyebrow">DEMO CREDENTIALS (PASSWORD: ResQ@123)</div>
          <div className="demo-account-grid">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.username}
                type="button"
                className="demo-account-btn"
                disabled={submitting}
                onClick={() => quickLogin(acc)}
              >
                <UserCheck size={15} />
                <div>
                  <strong>{acc.label}</strong>
                  <small>
                    {acc.username} · {acc.role} — {acc.note}
                  </small>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
