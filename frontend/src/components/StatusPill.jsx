export default function StatusPill({ children, tone = 'neutral', dot = false }) {
  return <span className={`status-pill ${tone}`}>{dot && <i />} {children}</span>
}
