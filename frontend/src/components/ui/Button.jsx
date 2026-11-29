import { LoaderCircle } from 'lucide-react'

const VARIANTS = {
  primary: 'bg-iris-300 text-ink-950 hover:bg-iris-200 disabled:bg-ink-700 disabled:text-ink-400',
  secondary:
    'border border-ink-600 bg-ink-800 text-ink-100 hover:border-ink-500 hover:bg-ink-700 disabled:opacity-50',
  ghost: 'text-ink-300 hover:bg-ink-800 hover:text-ink-50 disabled:opacity-50',
}

export default function Button({
  variant = 'primary',
  icon: Icon,
  loading = false,
  disabled = false,
  type = 'button',
  className = '',
  children,
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed ${VARIANTS[variant]} ${className}`}
      {...props}
    >
      {loading ? (
        <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
      ) : Icon ? (
        <Icon className="h-4 w-4" aria-hidden="true" />
      ) : null}
      {children}
    </button>
  )
}