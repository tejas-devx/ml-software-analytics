const clamp01 = (n) => Math.min(1, Math.max(0, n))

export default function ScoreMeter({ score, threshold }) {
  const flagged = score >= threshold
  const fill = flagged ? 'bg-risk-high' : 'bg-risk-low'

  return (
    <div>
      <div
        role="img"
        aria-label={`Model risk score ${score.toFixed(4)} on a scale of 0 to 1. Screening threshold ${threshold.toFixed(4)}.`}
        className="relative h-2 rounded-full bg-ink-800"
      >
        <div className={`h-full rounded-full ${fill}`} style={{ width: `${clamp01(score) * 100}%` }} />
        <div
          className="absolute -top-1 h-4 w-0.5 -translate-x-1/2 rounded-full bg-ink-100"
          style={{ left: `${clamp01(threshold) * 100}%` }}
        />
      </div>
      <div className="mt-1.5 flex justify-between text-[11px] tabular-nums text-ink-500">
        <span>0</span>
        <span>1</span>
      </div>
      <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-400">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-0.5 rounded-full bg-ink-100" aria-hidden="true" />
          Screening threshold
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className={`h-2 w-2 rounded-full ${fill}`} aria-hidden="true" />
          Model score
        </span>
      </div>
    </div>
  )
}