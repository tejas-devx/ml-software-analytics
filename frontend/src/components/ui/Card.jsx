export default function Card({ title, description, actions, children, className = '' }) {
  return (
    <section
      className={`rounded-xl border border-ink-700/60 bg-ink-900 shadow-[inset_0_1px_0_0_rgb(255_255_255/0.04)] ${className}`}
    >
      {(title || actions) && (
        <header className="flex items-start justify-between gap-3 border-b border-ink-800 px-5 py-4">
          <div>
            {title && <h2 className="text-sm font-semibold text-ink-50">{title}</h2>}
            {description && <p className="mt-0.5 text-xs text-ink-400">{description}</p>}
          </div>
          {actions}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  )
}