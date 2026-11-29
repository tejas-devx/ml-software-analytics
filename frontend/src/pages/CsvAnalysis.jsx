import { useId, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CircleAlert,
  Download,
  FileSpreadsheet,
  FileUp,
  FolderArchive,
  Info,
  LoaderCircle,
  RotateCcw,
  Search,
  Sparkles,
  X,
} from 'lucide-react'
import { predictBatch } from '../api/metrics'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import PageHeader from '../components/ui/PageHeader'
import RiskBadge from '../components/risk/RiskBadge'
import ScoreMeter from '../components/risk/ScoreMeter'
import { METRICS, METRIC_GROUPS } from '../lib/metricInfo'
import { SAMPLE_JEDIT_MODULES } from '../lib/sampleDataset'
import { sanitizeFilename, triggerTextDownload } from '../lib/exportMetrics'

const SORT_OPTIONS = [
  { key: 'risk_score_desc', label: 'Risk Score (High to Low)' },
  { key: 'risk_score_asc', label: 'Risk Score (Low to High)' },
  { key: 'name_asc', label: 'Class Name (A to Z)' },
  { key: 'loc_desc', label: 'Lines of Code (High to Low)' },
  { key: 'cbo_desc', label: 'Coupling (CBO) (High to Low)' },
  { key: 'max_cc_desc', label: 'Complexity (Max CC) (High to Low)' },
]

export default function CsvAnalysis() {
  const [phase, setPhase] = useState('idle') // idle | loading | success | error
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [errorDetails, setErrorDetails] = useState(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [riskFilter, setRiskFilter] = useState('all') // all | high_risk | low_risk
  const [sortBy, setSortBy] = useState('risk_score_desc')
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(25)
  const [inspectingModule, setInspectingModule] = useState(null)
  const [isDragOver, setIsDragOver] = useState(false)

  const fileInputRef = useRef(null)
  const searchInputId = useId()
  const sortSelectId = useId()
  const pageSizeSelectId = useId()

  async function processPayload(payload) {
    setPhase('loading')
    setError('')
    setErrorDetails(null)
    try {
      const response = await predictBatch(payload)
      if (!response?.summary || !Array.isArray(response?.modules)) {
        throw new Error('Server returned an unexpected data structure.')
      }
      setData(response)
      setPhase('success')
      setCurrentPage(1)
      setSearchQuery('')
      setRiskFilter('all')
    } catch (err) {
      setError(err.message || 'Failed to analyze metrics.')
      setErrorDetails(err.data || null)
      setPhase('error')
    }
  }

  function handleFileSelect(event) {
    const file = event.target.files?.[0]
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.csv')) {
      setError('Please choose a valid .csv file.')
      setErrorDetails(null)
      setPhase('error')
      return
    }
    const formData = new FormData()
    formData.append('file', file)
    processPayload(formData)
  }

  function handleDrop(event) {
    event.preventDefault()
    setIsDragOver(false)
    const file = event.dataTransfer.files?.[0]
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.csv')) {
      setError('Please drop a valid .csv file.')
      setErrorDetails(null)
      setPhase('error')
      return
    }
    const formData = new FormData()
    formData.append('file', file)
    processPayload(formData)
  }

  function handleLoadDemo() {
    processPayload({ modules: SAMPLE_JEDIT_MODULES })
  }

  function handleReset() {
    setData(null)
    setPhase('idle')
    setError('')
    setErrorDetails(null)
    setInspectingModule(null)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  const rawModules = data ? data.modules : null

  // Filter and sort modules
  const filteredModules = useMemo(() => {
    if (!rawModules) return []

    return rawModules
      .filter((m) => {
        if (riskFilter !== 'all' && m.risk_class !== riskFilter) return false
        if (searchQuery.trim()) {
          const query = searchQuery.toLowerCase()
          return m.name.toLowerCase().includes(query)
        }
        return true
      })
      .sort((a, b) => {
        switch (sortBy) {
          case 'risk_score_desc':
            return b.risk_score - a.risk_score
          case 'risk_score_asc':
            return a.risk_score - b.risk_score
          case 'name_asc':
            return a.name.localeCompare(b.name)
          case 'loc_desc':
            return (b.metrics?.loc ?? 0) - (a.metrics?.loc ?? 0)
          case 'cbo_desc':
            return (b.metrics?.cbo ?? 0) - (a.metrics?.cbo ?? 0)
          case 'max_cc_desc':
            return (b.metrics?.max_cc ?? 0) - (a.metrics?.max_cc ?? 0)
          default:
            return 0
        }
      })
  }, [rawModules, riskFilter, searchQuery, sortBy])

  // Pagination
  const totalPages = Math.ceil(filteredModules.length / pageSize) || 1
  const paginatedModules = useMemo(() => {
    const start = (currentPage - 1) * pageSize
    return filteredModules.slice(start, start + pageSize)
  }, [filteredModules, currentPage, pageSize])

  // CSV Export handler
  function handleExportCsv() {
    if (!data?.modules?.length) return

    const isCatBoost = data.summary?.model === 'catboost'
    const metricKeys = isCatBoost
      ? METRICS.map((m) => m.key)
      : Array.from(new Set(data.modules.flatMap((m) => Object.keys(m.metrics || {}))))

    const headers = [
      'name',
      'module_name',
      'risk_class',
      'risk_score',
      'threshold',
      'model',
      ...metricKeys,
    ]

    const escapeCsv = (val) => {
      if (val === null || val === undefined) return ''
      const str = String(val)
      if (str.includes(',') || str.includes('"') || str.includes('\n') || str.includes('\r')) {
        return `"${str.replace(/"/g, '""')}"`
      }
      return str
    }

    const rows = filteredModules.map((m) => {
      const metricVals = metricKeys.map((col) => {
        const v = m.metrics?.[col]
        return v !== undefined && v !== null ? v : ''
      })
      return [
        escapeCsv(m.name),
        escapeCsv(m.name),
        escapeCsv(m.risk_class),
        m.risk_score,
        data.summary.threshold,
        escapeCsv(data.summary.model),
        ...metricVals,
      ].join(',')
    })

    const csvContent = [headers.join(','), ...rows].join('\r\n')
    const rawName = data.summary?.filename || (isCatBoost ? 'JEdit_Core_Analytics' : 'Project_Structural_Risk')
    const safeName = sanitizeFilename(rawName, isCatBoost ? 'JEdit_Core_Analytics' : 'Project_Structural_Risk')
    const filename = `${safeName}_screened.csv`
    triggerTextDownload(csvContent, filename, 'text/csv;charset=utf-8')
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="CSV Metrics Analysis"
        description="Upload software metrics in PROMISE/CKJM CSV format for CatBoost defect screening, or repository metrics CSV exports for structural code quality risk assessment."
        actions={
          data ? (
            <div className="flex items-center gap-2">
              <Button variant="secondary" icon={RotateCcw} onClick={handleReset}>
                New Analysis
              </Button>
              <Button variant="primary" icon={Download} onClick={handleExportCsv}>
                Export Scored CSV
              </Button>
            </div>
          ) : null
        }
      />

      {/* Error notification */}
      {phase === 'error' && (() => {
        const isSourceMetricsIncompatible = Boolean(
          errorDetails?.is_source_metrics ||
            errorDetails?.code === 'INCOMPATIBLE_SOURCE_METRICS' ||
            (error && (error.includes('source-code metrics export') || error.includes('Incompatible Dataset'))),
        )

        return (
          <div
            className={`rounded-xl border p-4 text-sm transition-all ${
              isSourceMetricsIncompatible
                ? 'border-warn/40 bg-warn/10 text-ink-100 shadow-sm'
                : 'border-danger/40 bg-danger/10 text-ink-200'
            }`}
            role="alert"
          >
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-start gap-3">
                {isSourceMetricsIncompatible ? (
                  <Info className="mt-0.5 h-5 w-5 shrink-0 text-warn" aria-hidden="true" />
                ) : (
                  <CircleAlert className="mt-0.5 h-5 w-5 shrink-0 text-danger" aria-hidden="true" />
                )}
                <div className="space-y-2">
                  <p className={`font-semibold ${isSourceMetricsIncompatible ? 'text-warn' : 'text-danger'}`}>
                    {isSourceMetricsIncompatible
                      ? 'Incompatible Dataset: Scanned Source-Code Metrics'
                      : 'Analysis Failed'}
                  </p>
                  <p className="text-xs leading-relaxed text-ink-200">{error}</p>

                  {isSourceMetricsIncompatible && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 pt-1">
                      <Link
                        to="/projects"
                        className="inline-flex items-center gap-1.5 rounded-lg border border-iris-500/40 bg-iris-500/10 px-3 py-1.5 text-xs font-medium text-iris-300 transition-colors hover:bg-iris-500/20"
                      >
                        <FolderArchive className="h-3.5 w-3.5" />
                        <span>Explore Scanned Repositories</span>
                      </Link>
                      <Button
                        variant="secondary"
                        icon={Sparkles}
                        onClick={handleLoadDemo}
                        className="!py-1.5 !text-xs"
                      >
                        Load Benchmark Sample (jEdit 4.2)
                      </Button>
                    </div>
                  )}
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  setPhase(data ? 'success' : 'idle')
                  setErrorDetails(null)
                }}
                className="text-ink-400 hover:text-ink-100"
                aria-label="Dismiss error"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        )
      })()}

      {/* Upload Zone (shown when idle or error without data) */}
      {!data && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2">
            <Card
              title="Upload Metric Dataset"
              description="Drop a CSV file containing class-level software engineering metrics."
            >
              <div
                onDragOver={(e) => {
                  e.preventDefault()
                  setIsDragOver(true)
                }}
                onDragLeave={() => setIsDragOver(false)}
                onDrop={handleDrop}
                className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
                  isDragOver
                    ? 'border-iris-400 bg-iris-400/5'
                    : 'border-ink-700 bg-ink-850 hover:border-ink-500'
                }`}
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  accept=".csv"
                  onChange={handleFileSelect}
                  className="hidden"
                  id="csv-file-input"
                />

                {phase === 'loading' ? (
                  <div className="flex flex-col items-center py-6">
                    <LoaderCircle className="h-10 w-10 animate-spin text-iris-300" />
                    <p className="mt-4 text-sm font-medium text-ink-100">
                      Processing metric dataset…
                    </p>
                    <p className="mt-1 text-xs text-ink-400">
                      Vectorized CatBoost scoring and risk screening in progress.
                    </p>
                  </div>
                ) : (
                  <>
                    <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-ink-800 text-iris-300 ring-1 ring-ink-700">
                      <FileUp className="h-6 w-6" aria-hidden="true" />
                    </div>
                    <h3 className="mt-4 text-sm font-semibold text-ink-50">
                      Select or drag & drop a metric CSV file
                    </h3>
                    <p className="mt-1 text-xs text-ink-400">
                      Supports Jureczko PROMISE and CKJM metric formats up to 10MB.
                    </p>
                    <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
                      <Button
                        variant="primary"
                        icon={FileSpreadsheet}
                        onClick={() => fileInputRef.current?.click()}
                      >
                        Browse CSV File
                      </Button>
                      <Button
                        variant="secondary"
                        icon={Sparkles}
                        onClick={handleLoadDemo}
                      >
                        Load Benchmark Sample (jEdit 4.2)
                      </Button>
                    </div>
                  </>
                )}
              </div>
            </Card>
          </div>

          <div className="space-y-4">
            <Card title="Supported Metric Formats">
              <div className="space-y-3 text-xs leading-relaxed text-ink-300">
                <div className="rounded-lg border border-ink-800 bg-ink-850 p-3">
                  <p className="font-semibold text-ink-100 flex items-center gap-1.5">
                    <Sparkles className="h-3.5 w-3.5 text-iris-400" />
                    CatBoost ML Defect Screening
                  </p>
                  <p className="mt-1 text-ink-400 text-[11px]">
                    Requires 18 CKJM/PROMISE features (e.g., jEdit benchmark). Evaluated using the pre-trained CatBoost model at calibrated threshold <strong className="text-iris-300">0.1151</strong>.
                  </p>
                </div>

                <div className="rounded-lg border border-ink-800 bg-ink-850 p-3">
                  <p className="font-semibold text-ink-100 flex items-center gap-1.5">
                    <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-400" />
                    Scanned Source Code Metrics
                  </p>
                  <p className="mt-1 text-ink-400 text-[11px]">
                    Accepts metrics CSVs exported from scanned repositories. Evaluates structural risk using McCabe complexity (<code className="text-ink-200">max_cc &ge; 5</code>), size, and coupling (threshold <strong className="text-emerald-400">0.4000</strong>).
                  </p>
                </div>

                <div className="flex gap-2 rounded-lg border border-ink-700/60 bg-ink-850 p-2.5 text-[11px] text-ink-400">
                  <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-iris-300" aria-hidden="true" />
                  <p>
                    Module identifiers are auto-detected from columns named <code className="text-ink-200">name</code>, <code className="text-ink-200">class</code>, or <code className="text-ink-200">module</code>.
                  </p>
                </div>
              </div>
            </Card>
          </div>
        </div>
      )}

      {/* Analysis Results View */}
      {data && (
        <div className="space-y-6">
          {/* Compact Model & Dataset Header Strip */}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-iris-500/30 bg-iris-500/10 px-3 py-1 text-xs font-medium text-iris-300">
              <Sparkles className="h-3.5 w-3.5 text-iris-300" />
              <span>
                {data.summary.model === 'structural_rule_based'
                  ? 'Structural Quality Risk Assessment (Rule-based • Threshold: 0.4000)'
                  : 'CatBoost ML Defect Risk Screening (18 CK Features • Threshold: 0.1151)'}
              </span>
            </span>
            <span className="text-xs text-ink-400 font-mono">
              Dataset: {data.summary.filename || 'Direct Batch Input'}
            </span>
          </div>

          {/* Executive KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card className="!p-0">
              <div className="p-4">
                <p className="text-xs uppercase tracking-wider text-ink-400">Total Scanned Classes</p>
                <p className="mt-1.5 text-2xl font-semibold tabular-nums text-ink-50 sm:text-3xl">
                  {data.summary.total_modules}
                </p>
                <p className="mt-1 truncate text-xs text-ink-500">
                  {data.summary.filename || 'Direct Batch Input'}
                </p>
              </div>
            </Card>

            <Card className="!p-0">
              <div className="p-4">
                <div className="flex items-center justify-between">
                  <p className="text-xs uppercase tracking-wider text-ink-400">High Risk Classes</p>
                  <span className="inline-flex items-center rounded-full border border-risk-high/30 bg-risk-high/10 px-2 py-0.5 text-[11px] font-medium text-risk-high">
                    {data.summary.high_risk_percentage}%
                  </span>
                </div>
                <p className="mt-1.5 text-2xl font-semibold tabular-nums text-risk-high sm:text-3xl">
                  {data.summary.high_risk_count}
                </p>
                <p className="mt-1 text-xs text-ink-400">Above screening threshold</p>
              </div>
            </Card>

            <Card className="!p-0">
              <div className="p-4">
                <div className="flex items-center justify-between">
                  <p className="text-xs uppercase tracking-wider text-ink-400">Low Risk Classes</p>
                  <span className="inline-flex items-center rounded-full border border-risk-low/30 bg-risk-low/10 px-2 py-0.5 text-[11px] font-medium text-risk-low">
                    {(100 - data.summary.high_risk_percentage).toFixed(1)}%
                  </span>
                </div>
                <p className="mt-1.5 text-2xl font-semibold tabular-nums text-risk-low sm:text-3xl">
                  {data.summary.low_risk_count}
                </p>
                <p className="mt-1 text-xs text-ink-400">At or below threshold</p>
              </div>
            </Card>

            <Card className="!p-0">
              <div className="p-4">
                <div className="flex items-center justify-between">
                  <p className="text-xs uppercase tracking-wider text-ink-400">Average Risk Score</p>
                  <span className="rounded bg-ink-800 px-1.5 py-0.5 font-mono text-[10px] text-ink-400">
                    {data.summary.model === 'structural_rule_based' ? 'Structural Rules' : 'CatBoost'}
                  </span>
                </div>
                <p className="mt-1.5 text-2xl font-semibold tabular-nums text-ink-50 sm:text-3xl">
                  {data.summary.avg_risk_score.toFixed(4)}
                </p>
                <p className="mt-1 text-xs text-ink-400">
                  Threshold: <span className="tabular-nums text-ink-200">{data.summary.threshold}</span>
                </p>
              </div>
            </Card>
          </div>

          {/* Risk Distribution Visual Bar */}
          <Card title="Risk Distribution Breakdown">
            <div className="space-y-3">
              <div
                role="img"
                aria-label={`Risk breakdown: ${data.summary.high_risk_count} high risk modules (${data.summary.high_risk_percentage} percent), ${data.summary.low_risk_count} low risk modules.`}
                className="flex h-3 w-full overflow-hidden rounded-full bg-ink-800"
              >
                <div
                  className="bg-risk-high transition-all"
                  style={{ width: `${data.summary.high_risk_percentage}%` }}
                />
                <div
                  className="bg-risk-low transition-all"
                  style={{ width: `${100 - data.summary.high_risk_percentage}%` }}
                />
              </div>

              <div className="flex flex-wrap items-center justify-between text-xs text-ink-400">
                <div className="flex items-center gap-4">
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-risk-high" aria-hidden="true" />
                    High Risk: <strong className="text-ink-100">{data.summary.high_risk_count}</strong> ({data.summary.high_risk_percentage}%)
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full bg-risk-low" aria-hidden="true" />
                    Low Risk: <strong className="text-ink-100">{data.summary.low_risk_count}</strong> ({(100 - data.summary.high_risk_percentage).toFixed(1)}%)
                  </span>
                </div>
                <span className="text-[11px] text-ink-500">
                  Decision threshold calibrated at {data.summary.threshold} to prioritize recall
                </span>
              </div>
            </div>
          </Card>

          {/* Table Controls (Search, Filter, Sort) */}
          <Card className="!p-0">
            <div className="flex flex-col gap-3 border-b border-ink-800 p-4 sm:flex-row sm:items-center sm:justify-between">
              {/* Search input */}
              <div className="relative flex-1 sm:max-w-xs">
                <label htmlFor={searchInputId} className="sr-only">
                  Search classes or packages
                </label>
                <Search className="absolute left-3 top-2.5 h-4 w-4 text-ink-500" aria-hidden="true" />
                <input
                  id={searchInputId}
                  type="text"
                  placeholder="Filter classes or packages…"
                  value={searchQuery}
                  onChange={(e) => {
                    setSearchQuery(e.target.value)
                    setCurrentPage(1)
                  }}
                  className="w-full rounded-lg border border-ink-700 bg-ink-850 pl-9 pr-3 py-1.5 text-xs text-ink-100 placeholder:text-ink-500 focus:border-iris-400 focus:outline-none"
                />
              </div>

              {/* Filter pills & sort */}
              <div className="flex flex-wrap items-center gap-2">
                <div className="inline-flex rounded-lg border border-ink-700/80 bg-ink-850 p-0.5 text-xs">
                  <button
                    type="button"
                    onClick={() => {
                      setRiskFilter('all')
                      setCurrentPage(1)
                    }}
                    className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                      riskFilter === 'all'
                        ? 'bg-ink-700 text-ink-50 shadow-sm'
                        : 'text-ink-400 hover:text-ink-100'
                    }`}
                  >
                    All ({data.modules.length})
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setRiskFilter('high_risk')
                      setCurrentPage(1)
                    }}
                    className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                      riskFilter === 'high_risk'
                        ? 'bg-risk-high/15 text-risk-high shadow-sm'
                        : 'text-ink-400 hover:text-risk-high'
                    }`}
                  >
                    High Risk ({data.summary.high_risk_count})
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setRiskFilter('low_risk')
                      setCurrentPage(1)
                    }}
                    className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                      riskFilter === 'low_risk'
                        ? 'bg-risk-low/15 text-risk-low shadow-sm'
                        : 'text-ink-400 hover:text-risk-low'
                    }`}
                  >
                    Low Risk ({data.summary.low_risk_count})
                  </button>
                </div>

                {/* Sort selector */}
                <label htmlFor={sortSelectId} className="sr-only">
                  Sort table by
                </label>
                <select
                  id={sortSelectId}
                  value={sortBy}
                  onChange={(e) => setSortBy(e.target.value)}
                  className="rounded-lg border border-ink-700 bg-ink-850 px-2.5 py-1.5 text-xs text-ink-200 focus:border-iris-400 focus:outline-none"
                >
                  {SORT_OPTIONS.map((opt) => (
                    <option key={opt.key} value={opt.key}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Modules Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-ink-800 bg-ink-850/50 text-ink-400">
                    <th scope="col" className="px-4 py-3 font-medium">Class / Module</th>
                    <th scope="col" className="px-4 py-3 font-medium">Risk Status</th>
                    <th scope="col" className="px-4 py-3 font-medium tabular-nums">Score</th>
                    <th scope="col" className="px-4 py-3 font-medium tabular-nums">LOC</th>
                    <th scope="col" className="px-4 py-3 font-medium tabular-nums">CBO</th>
                    <th scope="col" className="px-4 py-3 font-medium tabular-nums">RFC</th>
                    <th scope="col" className="px-4 py-3 font-medium tabular-nums">Max CC</th>
                    <th scope="col" className="px-4 py-3 text-right font-medium">Inspect</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-800/60 font-mono">
                  {paginatedModules.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="py-8 text-center font-sans text-xs text-ink-400">
                        No classes match the filter criteria.
                      </td>
                    </tr>
                  ) : (
                    paginatedModules.map((module) => {
                      const isHigh = module.risk_class === 'high_risk'
                      return (
                        <tr
                          key={module.id}
                          className="transition-colors hover:bg-ink-850/40"
                        >
                          <td className="px-4 py-2.5">
                            <div className="max-w-md truncate font-sans font-medium text-ink-100" title={module.name}>
                              {module.name}
                            </div>
                          </td>
                          <td className="px-4 py-2.5 font-sans">
                            <RiskBadge riskClass={module.risk_class} size="md" />
                          </td>
                          <td className="px-4 py-2.5 tabular-nums">
                            <span
                              className={`font-semibold ${
                                isHigh ? 'text-risk-high' : 'text-risk-low'
                              }`}
                            >
                              {module.risk_score.toFixed(4)}
                            </span>
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-ink-300">
                            {module.metrics?.loc ?? module.metrics?.python_loc ?? '—'}
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-ink-300">
                            {module.metrics?.cbo ?? module.metrics?.cbo_approx ?? module.metrics?.python_imports ?? '—'}
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-ink-300">
                            {module.metrics?.rfc ?? '—'}
                          </td>
                          <td className="px-4 py-2.5 tabular-nums text-ink-300">
                            {module.metrics?.max_cc ?? module.metrics?.python_max_cc ?? '—'}
                          </td>
                          <td className="px-4 py-2.5 text-right font-sans">
                            <button
                              type="button"
                              onClick={() => setInspectingModule(module)}
                              className="rounded px-2 py-1 text-xs text-iris-300 hover:bg-iris-400/10 hover:text-iris-200"
                            >
                              Details
                            </button>
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination footer */}
            <div className="flex flex-col items-center justify-between gap-3 border-t border-ink-800 px-4 py-3 sm:flex-row text-xs text-ink-400">
              <div className="flex items-center gap-3">
                <span>
                  Showing <span className="font-medium text-ink-100">{filteredModules.length > 0 ? (currentPage - 1) * pageSize + 1 : 0}</span> to{' '}
                  <span className="font-medium text-ink-100">
                    {Math.min(currentPage * pageSize, filteredModules.length)}
                  </span>{' '}
                  of <span className="font-medium text-ink-100">{filteredModules.length}</span> classes
                </span>

                <div className="flex items-center gap-1.5">
                  <label htmlFor={pageSizeSelectId} className="text-ink-500">
                    Rows:
                  </label>
                  <select
                    id={pageSizeSelectId}
                    value={pageSize}
                    onChange={(e) => {
                      setPageSize(Number(e.target.value))
                      setCurrentPage(1)
                    }}
                    className="rounded border border-ink-700 bg-ink-850 px-1.5 py-0.5 text-xs text-ink-200"
                  >
                    <option value={10}>10</option>
                    <option value={25}>25</option>
                    <option value={50}>50</option>
                    <option value={100}>100</option>
                  </select>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={currentPage <= 1}
                  onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                  className="rounded-lg border border-ink-700 bg-ink-850 px-2.5 py-1 text-xs text-ink-200 disabled:opacity-40"
                >
                  Previous
                </button>
                <span>
                  Page {currentPage} of {totalPages}
                </span>
                <button
                  type="button"
                  disabled={currentPage >= totalPages}
                  onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                  className="rounded-lg border border-ink-700 bg-ink-850 px-2.5 py-1 text-xs text-ink-200 disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Slide-over Inspection Drawer / Modal */}
      {inspectingModule && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink-950/80 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
        >
          <div className="relative max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-ink-700/80 bg-ink-900 p-6 shadow-2xl">
            <button
              type="button"
              onClick={() => setInspectingModule(null)}
              className="absolute right-4 top-4 rounded-lg p-1.5 text-ink-400 hover:bg-ink-800 hover:text-ink-100"
              aria-label="Close details"
            >
              <X className="h-5 w-5" />
            </button>

            <div>
              <p className="text-xs uppercase tracking-wider text-ink-400">Module Inspection</p>
              <h3 className="mt-1 break-all text-base font-semibold text-ink-50">
                {inspectingModule.name}
              </h3>
            </div>

            {/* Risk Assessment Overview */}
            <div className="mt-5 rounded-xl border border-ink-800 bg-ink-850 p-4">
              <div className="flex items-center justify-between">
                <div>
                  <RiskBadge riskClass={inspectingModule.risk_class} size="lg" />
                  <p className="mt-1.5 text-xs text-ink-400">
                    Model Risk Score: <span className="font-mono font-semibold text-ink-100">{inspectingModule.risk_score.toFixed(4)}</span>
                  </p>
                </div>
                <div className="text-right">
                  <span className="text-[11px] text-ink-500">Threshold: {data?.summary?.threshold}</span>
                </div>
              </div>
              <div className="mt-3">
                <ScoreMeter
                  score={inspectingModule.risk_score}
                  threshold={data?.summary?.threshold ?? 0.1151}
                />
              </div>
            </div>

            {/* Metrics Breakdown */}
            <div className="mt-6 space-y-5">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-ink-400">
                {data.summary.model === 'structural_rule_based'
                  ? 'Extracted Structural Code Metrics'
                  : '18 Object-Oriented Metrics Breakdown'}
              </h4>

              {data.summary.model === 'structural_rule_based' ? (
                <div className="rounded-xl border border-ink-800 bg-ink-850/60 p-4">
                  <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
                    {Object.entries(inspectingModule.metrics || {}).map(([key, val]) => (
                      <div key={key} className="rounded-lg border border-ink-750 bg-ink-900 p-2 text-xs">
                        <div className="flex items-baseline justify-between">
                          <span className="font-mono text-[11px] font-medium text-ink-300">{key}</span>
                          <span className="font-mono font-semibold text-ink-50 tabular-nums">
                            {val !== undefined && val !== null ? val : '—'}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                METRIC_GROUPS.map((group) => {
                const groupMetrics = METRICS.filter((m) => m.group === group.id)
                return (
                  <div key={group.id} className="rounded-xl border border-ink-800 bg-ink-850/60 p-3.5">
                    <p className="text-xs font-semibold text-iris-300">{group.title}</p>
                    <p className="text-[11px] text-ink-400">{group.description}</p>
                    <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
                      {groupMetrics.map((m) => {
                        const val = inspectingModule.metrics?.[m.key]
                        return (
                          <div
                            key={m.key}
                            className="rounded-lg border border-ink-750 bg-ink-900 p-2 text-xs"
                          >
                            <div className="flex items-baseline justify-between">
                              <span className="font-mono text-[11px] font-medium text-ink-300">{m.key}</span>
                              <span className="font-mono font-semibold text-ink-50 tabular-nums">
                                {val !== undefined ? val : '—'}
                              </span>
                            </div>
                            <p className="mt-0.5 truncate text-[10px] text-ink-500" title={m.name}>
                              {m.name}
                            </p>
                          </div>
                        )
                      })}
                    </div>
                  </div>
                )
              }))}
            </div>

            <div className="mt-6 flex justify-end">
              <Button variant="secondary" onClick={() => setInspectingModule(null)}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
