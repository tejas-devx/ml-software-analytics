import { ShieldAlert, ShieldCheck } from 'lucide-react'

const STYLES = {
  high_risk: {
    label: 'High risk',
    Icon: ShieldAlert,
    className: 'border-risk-high/30 bg-risk-high/10 text-risk-high',
  },
  low_risk: {
    label: 'Low risk',
    Icon: ShieldCheck,
    className: 'border-risk-low/30 bg-risk-low/10 text-risk-low',
  },
}

const SIZES = {
  md: 'px-2.5 py-1 text-xs font-medium',
  lg: 'px-3 py-1.5 text-sm font-semibold',
}

export default function RiskBadge({ riskClass, size = 'md' }) {
  const style = STYLES[riskClass]
  if (!style) {
    // Unknown class: show it as-is in a neutral badge instead of guessing.
    return (
      <span className={`inline-flex rounded-full border border-ink-600 bg-ink-800 text-ink-300 ${SIZES[size]}`}>
        {String(riskClass)}
      </span>
    )
  }
  const { label, Icon, className } = style
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border ${className} ${SIZES[size]}`}>
      <Icon className={size === 'lg' ? 'h-4 w-4' : 'h-3.5 w-3.5'} aria-hidden="true" />
      {label}
    </span>
  )
}