import { clsx } from 'clsx'

// ── Button ─────────────────────────────────────────────────────────────────
export function Button({ children, variant = 'default', size = 'md', className, disabled, ...props }) {
  return (
    <button
      className={clsx('btn', `btn-${variant}`, `btn-${size}`, className)}
      disabled={disabled}
      {...props}
    >
      {children}
    </button>
  )
}

// ── Input ──────────────────────────────────────────────────────────────────
export function Input({ label, className, ...props }) {
  return (
    <div className={clsx('input-wrap', className)}>
      {label && <label className="input-label">{label}</label>}
      <input className="input-field" {...props} />
    </div>
  )
}

// ── Textarea ───────────────────────────────────────────────────────────────
export function Textarea({ label, className, ...props }) {
  return (
    <div className={clsx('input-wrap', className)}>
      {label && <label className="input-label">{label}</label>}
      <textarea className="input-field textarea-field" {...props} />
    </div>
  )
}

// ── Select ─────────────────────────────────────────────────────────────────
export function Select({ label, options = [], className, ...props }) {
  return (
    <div className={clsx('input-wrap', className)}>
      {label && <label className="input-label">{label}</label>}
      <select className="input-field select-field" {...props}>
        {options.map((o) => (
          <option key={o.value} value={o.value}>{o.label}</option>
        ))}
      </select>
    </div>
  )
}

// ── Badge ──────────────────────────────────────────────────────────────────
export function Badge({ children, color, className }) {
  return (
    <span className={clsx('badge', className)} style={color ? { borderColor: color, color } : {}}>
      {children}
    </span>
  )
}

// ── Spinner ────────────────────────────────────────────────────────────────
export function Spinner({ size = 16 }) {
  return (
    <span
      style={{
        display: 'inline-block',
        width: size, height: size,
        border: `2px solid var(--border-bright)`,
        borderTopColor: 'var(--amber-core)',
        borderRadius: '50%',
        animation: 'spin 0.7s linear infinite',
        flexShrink: 0,
      }}
    />
  )
}

// ── Toggle ─────────────────────────────────────────────────────────────────
export function Toggle({ checked, onChange, label }) {
  return (
    <label className="toggle-wrap">
      <span className="toggle-label">{label}</span>
      <div className={clsx('toggle', checked && 'toggle-on')} onClick={() => onChange(!checked)}>
        <div className="toggle-thumb" />
      </div>
    </label>
  )
}
