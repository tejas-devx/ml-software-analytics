import { useEffect, useState } from 'react'
import { getHealth } from '../../api/health'

const STATES = {
  checking: {
    label: 'Checking…',
    pill: 'border-slate-200 bg-slate-50 text-slate-600',
    dot: 'bg-slate-400',
  },
  online: {
    label: 'Backend online',
    pill: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    dot: 'bg-emerald-500',
  },
  offline: {
    label: 'Backend offline',
    pill: 'border-rose-200 bg-rose-50 text-rose-700',
    dot: 'bg-rose-500',
  },
}

export default function BackendStatus() {
  const [state, setState] = useState('checking')

  useEffect(() => {
    let active = true
    getHealth()
      .then(() => active && setState('online'))
      .catch(() => active && setState('offline'))
    return () => {
      active = false
    }
  }, [])

  function recheck() {
    setState('checking')
    getHealth()
      .then(() => setState('online'))
      .catch(() => setState('offline'))
  }

  const { label, pill, dot } = STATES[state]

  return (
    <button
      type="button"
      onClick={recheck}
      title="Click to re-check the backend connection"
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${pill}`}
    >
      <span className={`h-2 w-2 rounded-full ${dot}`} aria-hidden="true" />
      {label}
    </button>
  )
}