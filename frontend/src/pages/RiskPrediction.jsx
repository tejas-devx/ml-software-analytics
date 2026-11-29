import { useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { CircleAlert, Gauge, Info, LoaderCircle, RotateCcw, Sparkles, TriangleAlert } from 'lucide-react'
import { predictRisk } from '../api/metrics'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import PageHeader from '../components/ui/PageHeader'
import RiskBadge from '../components/risk/RiskBadge'
import ScoreMeter from '../components/risk/ScoreMeter'
import { EXAMPLE_VALUES, METRICS, METRIC_GROUPS } from '../lib/metricInfo'

const MODEL_LABELS = { catboost: 'CatBoost', random_forest: 'Random Forest', xgboost: 'XGBoost' }

const EMPTY_VALUES = Object.fromEntries(METRICS.map((m) => [m.key, '']))
const EXAMPLE_STRINGS = Object.fromEntries(
  Object.entries(EXAMPLE_VALUES).map(([key, value]) => [key, String(value)]),
)

// Empty input is an error, never silently 0. Only plain decimal or scientific notation is accepted.
function validateField(raw) {
  const text = String(raw ?? '').trim()
  if (text === '') return { error: 'Required' }
  if (!/^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$/.test(text)) return { error: 'Enter a number' }
  const value = Number(text)
  if (!Number.isFinite(value)) return { error: 'Enter a finite number' }
  if (value < 0) return { error: 'Cannot be negative' }
  return { value }
}

function isValidResult(data) {
  return (
    data &&
    Number.isFinite(data.risk_score) &&
    Number.isFinite(data.threshold) &&
    (data.risk_class === 'high_risk' || data.risk_class === 'low_risk')
  )
}

function MetricField({ metric, value, error, warning, onChange, onBlur }) {
  const id = `metric-${metric.key}`
  const describedBy = [`${id}-help`, error && `${id}-error`, warning && `${id}-warn`]
    .filter(Boolean)
    .join(' ')

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 flex items-baseline justify-between gap-2">
        <span className="font-mono text-xs font-medium text-iris-300">{metric.key}</span>
        <span className="truncate text-xs text-ink-400">{metric.name}</span>
      </label>
      <input
        id={id}
        type="text"
        inputMode="decimal"
        autoComplete="off"
        spellCheck={false}
        value={value}
        onChange={(event) => onChange(metric.key, event.target.value)}
        onBlur={() => onBlur(metric.key)}
        aria-invalid={error ? 'true' : undefined}
        aria-describedby={describedBy}
        className={`w-full rounded-lg border bg-ink-850 px-3 py-2 text-sm tabular-nums text-ink-50 placeholder:text-ink-500 hover:border-ink-500 ${
          error ? 'border-danger/60' : 'border-ink-600'
        }`}
        placeholder="0"
      />
      <p id={`${id}-help`} className="mt-1 text-xs leading-snug text-ink-500">
        {metric.help}
      </p>
      {error && (
        <p id={`${id}-error`} className="mt-1 text-xs font-medium text-danger">
          {error}
        </p>
      )}
      {!error && warning && (
        <p id={`${id}-warn`} className="mt-1 text-xs text-warn">
          {warning}
        </p>
      )}
    </div>
  )
}

function ResultPanel({ phase, result, apiError, stale, onRetry }) {
  if (phase === 'loading') {
    return (
      <div className="flex flex-col items-center px-6 py-12 text-center" aria-busy="true">
        <LoaderCircle className="h-6 w-6 animate-spin text-iris-300" aria-hidden="true" />
        <p className="mt-3 text-sm text-ink-300">Scoring module…</p>
      </div>
    )
  }

  if (phase === 'error') {
    return (
      <div className="space-y-4" role="alert">
        <div className="flex gap-3 rounded-lg border border-danger/30 bg-danger/10 p-3">
          <CircleAlert className="mt-0.5 h-4 w-4 shrink-0 text-danger" aria-hidden="true" />
          <div className="text-sm">
            <p className="font-medium text-danger">The assessment could not be completed</p>
            <p className="mt-1 text-ink-200">{apiError}</p>
          </div>
        </div>
        <p className="text-xs text-ink-400">Your inputs have not been changed.</p>
        <Button variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      </div>
    )
  }

  if (phase === 'success' && result) {
    const flagged = result.risk_class === 'high_risk'
    const modelLabel = MODEL_LABELS[result.model] ?? result.model

    return (
      <div className="space-y-5">
        {stale && (
          <div className="flex gap-2 rounded-lg border border-warn/30 bg-warn/10 p-3 text-xs text-warn">
            <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <p>Inputs have changed since this result. Run the assessment again to update it.</p>
          </div>
        )}

        <div className={`space-y-5 ${stale ? 'opacity-60' : ''}`}>
          <div>
            <RiskBadge riskClass={result.risk_class} size="lg" />
            <p className="mt-2 text-sm text-ink-300">
              {flagged ? 'Above screening threshold' : 'At or below screening threshold'}
            </p>
          </div>

          <div>
            <p className="text-xs uppercase tracking-wider text-ink-400">Model risk score</p>
            <p className="mt-1 text-4xl font-semibold tabular-nums tracking-tight text-ink-50">
              {result.risk_score.toFixed(4)}
            </p>
          </div>

          <ScoreMeter score={result.risk_score} threshold={result.threshold} />

          <dl className="divide-y divide-ink-800 rounded-lg border border-ink-800 text-sm">
            <div className="flex justify-between px-3 py-2">
              <dt className="text-ink-400">Screening threshold</dt>
              <dd className="tabular-nums text-ink-100">{result.threshold.toFixed(4)}</dd>
            </div>
            <div className="flex justify-between px-3 py-2">
              <dt className="text-ink-400">Model</dt>
              <dd className="text-ink-100">{modelLabel}</dd>
            </div>
          </dl>

          <p className="text-sm leading-relaxed text-ink-200">
            {flagged
              ? 'This class scores above the screening threshold, so it is a candidate for closer review. This is not evidence that it contains a defect.'
              : 'This class scores at or below the screening threshold. That does not guarantee it is free of defects.'}
          </p>

          <p className="text-xs leading-relaxed text-ink-400">
            The score is a model output for ranking classes by relative risk. It is not a calibrated
            probability. The threshold favours catching defect-prone classes over avoiding false alarms,
            so many flagged classes will not contain defects. See{' '}
            <Link to="/evaluation" className="text-iris-300 underline underline-offset-2 hover:text-iris-200">
              Model Evaluation
            </Link>{' '}
            for measured results.
          </p>
        </div>
      </div>
    )
  }

  return (
    <EmptyState
      icon={Gauge}
      title="No assessment yet"
      description="Enter the 18 metrics, or load example values, then run the assessment."
    />
  )
}

export default function RiskPrediction() {
  const [values, setValues] = useState(EMPTY_VALUES)
  const [touched, setTouched] = useState({})
  const [submitted, setSubmitted] = useState(false)
  const [phase, setPhase] = useState('idle') // idle | loading | success | error
  const [result, setResult] = useState(null)
  const [apiError, setApiError] = useState('')
  const [stale, setStale] = useState(false)

  const requestId = useRef(0)
  const lastPayload = useRef(null)
  const resultRef = useRef(null)

  const fieldState = useMemo(
    () => Object.fromEntries(METRICS.map((m) => [m.key, validateField(values[m.key])])),
    [values],
  )
  const invalidKeys = METRICS.filter((m) => fieldState[m.key].error).map((m) => m.key)

  function handleChange(key, text) {
    setValues((prev) => ({ ...prev, [key]: text }))
    if (phase === 'success') setStale(true)
  }

  function handleBlur(key) {
    setTouched((prev) => ({ ...prev, [key]: true }))
  }

  async function runAssessment(payload) {
    const id = ++requestId.current
    lastPayload.current = payload
    setPhase('loading')
    setApiError('')
    setStale(false)

    try {
      const data = await predictRisk(payload)
      if (id !== requestId.current) return
      if (!isValidResult(data)) throw new Error('The server returned an unexpected response.')
      setResult(data)
      setPhase('success')
      if (window.matchMedia('(max-width: 1023px)').matches) {
        resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }
    } catch (err) {
      if (id !== requestId.current) return
      setApiError(err.message || 'Something went wrong.')
      setPhase('error')
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    setSubmitted(true)
    if (invalidKeys.length > 0) {
      document.getElementById(`metric-${invalidKeys[0]}`)?.focus()
      return
    }
    runAssessment(Object.fromEntries(METRICS.map((m) => [m.key, fieldState[m.key].value])))
  }

  function handleExample() {
    setValues(EXAMPLE_STRINGS)
    setTouched({})
    setSubmitted(false)
    if (phase === 'success') setStale(true)
  }

  function handleReset() {
    requestId.current += 1 // ignore any request still in flight
    setValues(EMPTY_VALUES)
    setTouched({})
    setSubmitted(false)
    setPhase('idle')
    setResult(null)
    setApiError('')
    setStale(false)
    document.getElementById(`metric-${METRICS[0].key}`)?.focus()
  }

  return (
    <>
      <PageHeader
        title="Risk Prediction"
        description="Score a single class from its 18 software metrics. The result is a screening estimate, not a confirmed defect."
      />

      <div className="mb-6 flex gap-2.5 rounded-lg border border-ink-700/60 bg-ink-850 p-3 text-xs text-ink-400">
        <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <p>
          Metric definitions follow the PROMISE/Jureczko jEdit dataset the model was trained on. Values
          produced by other tools may be defined differently, which can reduce the score’s reliability.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_22rem] xl:grid-cols-[minmax(0,1fr)_24rem]">
        <form onSubmit={handleSubmit} noValidate className="min-w-0 space-y-6" aria-label="Software metrics">
          {METRIC_GROUPS.map((group) => (
            <Card key={group.id} title={group.title} description={group.description}>
              <div className="grid gap-x-4 gap-y-5 sm:grid-cols-2">
                {METRICS.filter((m) => m.group === group.id).map((metric) => {
                  const state = fieldState[metric.key]
                  const showError = (touched[metric.key] || submitted) && state.error
                  const warning =
                    metric.softMax !== undefined && state.value !== undefined && state.value > metric.softMax
                      ? `Higher than the usual range (0 to ${metric.softMax}). Double-check this value.`
                      : null
                  return (
                    <MetricField
                      key={metric.key}
                      metric={metric}
                      value={values[metric.key]}
                      error={showError ? state.error : null}
                      warning={warning}
                      onChange={handleChange}
                      onBlur={handleBlur}
                    />
                  )
                })}
              </div>
            </Card>
          ))}

          {submitted && invalidKeys.length > 0 && (
            <div
              role="alert"
              className="flex gap-2.5 rounded-lg border border-danger/30 bg-danger/10 p-3 text-sm text-danger"
            >
              <CircleAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
              <p>
                {invalidKeys.length} {invalidKeys.length === 1 ? 'field needs' : 'fields need'} attention
                before the assessment can run.
              </p>
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" loading={phase === 'loading'} icon={Gauge}>
              Run assessment
            </Button>
            <Button variant="secondary" icon={Sparkles} onClick={handleExample}>
              Load example values
            </Button>
            <Button variant="ghost" icon={RotateCcw} onClick={handleReset}>
              Reset
            </Button>
          </div>
        </form>

        <div ref={resultRef} className="scroll-mt-20 lg:sticky lg:top-20 lg:self-start" aria-live="polite">
          <Card title="Assessment" description="Latest result for the metrics entered">
            <ResultPanel
              phase={phase}
              result={result}
              apiError={apiError}
              stale={stale}
              onRetry={() => lastPayload.current && runAssessment(lastPayload.current)}
            />
          </Card>
        </div>
      </div>
    </>
  )
}