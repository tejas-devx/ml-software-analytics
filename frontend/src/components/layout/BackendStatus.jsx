import { useEffect, useState } from 'react'
import { getHealth } from '../../api/health'

const STATES = {
  checking: {
    label: 'Checking…',
    pill: 'border-ink-700 bg-ink-800 text-ink-300',
    dot: 'bg-ink-400 animate-pulse',
  },
  online: {
    label: 'Backend online',
    pill: 'border-risk-low/30 bg-risk-low/10 text-risk-low',
    dot: 'bg-risk-low',
  },
  offline: {
    label: 'Backend offline',
    pill: 'border-danger/30 bg-danger/10 text-danger',
    dot: 'bg-danger',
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
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium transition-colors ${pill}`}
    >
      <span className={`h-2 w-2 rounded-full ${dot}`} aria-hidden="true" />
      {label}
    </button>
  )
}