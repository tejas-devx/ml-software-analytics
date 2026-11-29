import { useEffect, useId, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Code2,
  Download,
  FileCode2,
  FileText,
  LoaderCircle,
  Play,
  RotateCcw,
  Search,
  SlidersHorizontal,
  X,
} from 'lucide-react'
import { getProject, getProjectModules, getProjectReport, scanProject } from '../api/projects'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import {
  exportMetricsToCsv,
  downloadProjectMetricsFromBackend,
  downloadProjectMlScreenedCsvFromBackend,
} from '../lib/exportMetrics'
import {
  JAVA_METRIC_DEFINITIONS,
  PYTHON_METRIC_DEFINITIONS,
} from '../lib/extractedMetricInfo'

export default function ProjectMetricsView() {
  const { id } = useParams()
  const projectId = parseInt(id, 10)

  const [project, setProject] = useState(null)
  const [modulesData, setModulesData] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isScanning, setIsScanning] = useState(false)
  const [isExporting, setIsExporting] = useState(false)
  const [isExportingMl, setIsExportingMl] = useState(false)
  const [scanMessage, setScanMessage] = useState(null)
  const [showWarnings, setShowWarnings] = useState(false)
  const [refreshTrigger, setRefreshTrigger] = useState(0)

  // Filters & Pagination
  const [search, setSearch] = useState('')
  const [moduleType, setModuleType] = useState('')
  const [sortBy, setSortBy] = useState('loc_desc')
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(25)

  // Inspection Drawer
  const [inspectedModule, setInspectedModule] = useState(null)

  const searchInputId = useId()
  const typeSelectId = useId()
  const sortSelectId = useId()
  const pageSizeSelectId = useId()

  useEffect(() => {
    let ignore = false
    Promise.all([
      getProject(projectId),
      getProjectModules(projectId, {
        page: currentPage,
        page_size: pageSize,
        search,
        type: moduleType,
        sort: sortBy,
      }),
    ])
      .then(([projRes, modulesRes]) => {
        if (!ignore) {
          setProject(projRes)
          setModulesData(modulesRes)
          setIsLoading(false)
        }
      })
      .catch((err) => {
        if (!ignore) {
          setScanMessage({ type: 'error', text: err.message || 'Failed to load project metrics.' })
          setIsLoading(false)
        }
      })
    return () => {
      ignore = true
    }
  }, [projectId, currentPage, pageSize, sortBy, moduleType, search, refreshTrigger])

  function handleSearchSubmit(e) {
    e.preventDefault()
    setIsLoading(true)
    setCurrentPage(1)
    setRefreshTrigger((prev) => prev + 1)
  }

  async function handleScan() {
    setIsScanning(true)
    setScanMessage(null)
    try {
      const res = await scanProject(projectId)
      setScanMessage({
        type: 'success',
        text: `Scan completed in ${res.duration_seconds}s. Extracted ${res.scanned_modules_count} modules with ${res.total_metrics_count} metrics.`,
      })
      setIsLoading(true)
      setCurrentPage(1)
      setRefreshTrigger((prev) => prev + 1)
    } catch (err) {
      setScanMessage({
        type: 'error',
        text: err.message || 'Codebase scanning failed.',
      })
    } finally {
      setIsScanning(false)
    }
  }

  async function handleExportCsv() {
    setIsExporting(true)
    try {
      await downloadProjectMetricsFromBackend(projectId, project?.name || `project_${projectId}`)
    } catch {
      try {
        const reportData = await getProjectReport(projectId)
        exportMetricsToCsv(reportData, project?.name || `project_${projectId}`)
      } catch (err) {
        setScanMessage({
          type: 'error',
          text: err.message || 'Failed to export codebase metrics CSV.',
        })
      }
    } finally {
      setIsExporting(false)
    }
  }

  async function handleExportMlCsv() {
    setIsExportingMl(true)
    try {
      await downloadProjectMlScreenedCsvFromBackend(projectId, project?.name || `project_${projectId}`)
    } catch (err) {
      setScanMessage({
        type: 'error',
        text: err.message || 'Failed to export ML-screened metrics CSV.',
      })
    } finally {
      setIsExportingMl(false)
    }
  }

  const isJava = (project?.primary_language || modulesData?.primary_language) === 'java'
  const isPython = (project?.primary_language || modulesData?.primary_language) === 'python'
  const isUnscanned = modulesData?.status === 'unscanned' || (!isLoading && (!modulesData?.results || modulesData.count === 0) && !modulesData?.analysis_run_id)

  const metricDefs = isJava ? JAVA_METRIC_DEFINITIONS : PYTHON_METRIC_DEFINITIONS
  const summary = modulesData?.summary || { total_modules: 0, total_loc: 0, avg_cc: 0, max_cc: 0 }
  const warnings = modulesData?.warnings || []
  const hasDefectPredictions = Boolean(
    summary.has_defect_predictions ||
    modulesData?.results?.some((m) => m.risk_score !== undefined && m.risk_score !== null)
  )

  return (
    <div className="space-y-6">
      {/* Top Breadcrumb & Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <Link
            to="/projects"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-ink-400 hover:text-ink-200"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Managed Projects
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-ink-50">
              {project?.name || `Project #${projectId}`}
            </h1>
            {isJava && (
              <span className="inline-flex items-center gap-1 rounded-full border border-iris-400/30 bg-iris-400/10 px-2.5 py-0.5 text-xs font-medium text-iris-300">
                <Code2 className="h-3 w-3" />
                Java AST Metrics
              </span>
            )}
            {isPython && (
              <span className="inline-flex items-center gap-1 rounded-full border border-warn/30 bg-warn/10 px-2.5 py-0.5 text-xs font-medium text-warn">
                <Code2 className="h-3 w-3" />
                Python AST Metrics
              </span>
            )}
            {modulesData?.status === 'completed' && (
              <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-400">
                <CheckCircle2 className="h-3 w-3" />
                Scanned
              </span>
            )}
          </div>
          <p className="mt-1 text-xs text-ink-400">
            Source code static inspection, AST parsing, and baseline structural software metrics.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {hasDefectPredictions && (
            <Button
              variant="secondary"
              icon={Download}
              loading={isExportingMl}
              disabled={isUnscanned || isLoading}
              onClick={handleExportMlCsv}
              title="Download 18-feature model-screened CSV with defect risk predictions"
            >
              Export ML Scored CSV
            </Button>
          )}

          <Button
            variant="secondary"
            icon={Download}
            loading={isExporting}
            disabled={isUnscanned || isLoading}
            onClick={handleExportCsv}
            title={isUnscanned ? 'Scan project to export metrics' : 'Download extracted structural metrics CSV'}
          >
            Export Metrics CSV
          </Button>

          <Link
            to={`/reports?project=${projectId}`}
            className="inline-flex items-center gap-2 rounded-lg border border-ink-700 bg-ink-800/80 px-3.5 py-2 text-xs font-semibold text-ink-200 transition-colors hover:border-iris-500/40 hover:bg-iris-500/10 hover:text-iris-300"
          >
            <FileText className="h-3.5 w-3.5" />
            Audit Report
          </Link>

          <Button
            variant="secondary"
            icon={RotateCcw}
            loading={isScanning}
            onClick={handleScan}
          >
            {isUnscanned ? 'Scan Codebase' : 'Rescan Codebase'}
          </Button>
        </div>
      </div>

      {/* Scan Feedback Banner */}
      {scanMessage && (
        <div
          role="status"
          className={`flex items-start gap-3 rounded-xl border p-4 text-xs ${
            scanMessage.type === 'success'
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
              : 'border-danger/30 bg-danger/10 text-danger'
          }`}
        >
          {scanMessage.type === 'success' ? (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
          ) : (
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-danger" />
          )}
          <div className="flex-1 font-medium leading-relaxed">{scanMessage.text}</div>
          <button
            type="button"
            onClick={() => setScanMessage(null)}
            className="text-ink-400 hover:text-ink-200"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Status strip for ML defect risk screening (compact & non-intrusive) */}
      {hasDefectPredictions && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-iris-500/30 bg-iris-500/10 px-4 py-2.5 text-xs text-ink-200">
          <div className="flex items-center gap-2">
            <span className="flex h-2 w-2 rounded-full bg-iris-400 animate-pulse" />
            <span className="font-semibold text-iris-200">CatBoost ML Defect Screening Active</span>
            <span className="text-ink-400">• Threshold: <strong className="font-mono text-ink-100">0.1151</strong> (18 CK bytecode features)</span>
          </div>
          <span className="text-[11px] text-ink-400">Experimental defect estimates to prioritize code review</span>
        </div>
      )}

      {/* Parser Warnings Alert (if any files failed or were skipped) */}
      {warnings.length > 0 && (
        <div className="rounded-xl border border-warn/30 bg-warn/10 p-4 text-xs text-warn">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2 font-semibold">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>
                {warnings.length} Parser Warning{warnings.length > 1 ? 's' : ''} during scan
              </span>
            </div>
            <button
              type="button"
              onClick={() => setShowWarnings((prev) => !prev)}
              className="text-xs underline hover:text-warn-light"
            >
              {showWarnings ? 'Hide warnings' : 'View warnings'}
            </button>
          </div>
          <p className="mt-1 text-ink-300">
            Files with syntax errors were safely isolated. All remaining valid files in the codebase were successfully parsed.
          </p>
          {showWarnings && (
            <ul className="mt-3 max-h-40 space-y-1 overflow-y-auto rounded-lg border border-warn/20 bg-ink-900/60 p-2.5 font-mono text-[11px] text-warn/90">
              {warnings.map((w, idx) => (
                <li key={idx} className="truncate">
                  {w}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Unscanned State Call to Action */}
      {isUnscanned ? (
        <Card>
          <div className="flex flex-col items-center py-12 text-center">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-ink-800 text-iris-300 ring-1 ring-ink-700">
              <FileCode2 className="h-7 w-7" />
            </div>
            <h3 className="mt-4 text-base font-semibold text-ink-50">
              Codebase Has Not Been Scanned Yet
            </h3>
            <p className="mt-1 max-w-md text-xs leading-relaxed text-ink-400">
              Click below to initiate AST static parsing and extract baseline software metrics (LOC, methods, cyclomatic complexity, coupling, and inheritance) for this repository.
            </p>
            <div className="mt-6">
              <Button
                variant="primary"
                icon={Play}
                loading={isScanning}
                onClick={handleScan}
              >
                Scan Codebase Now
              </Button>
            </div>
          </div>
        </Card>
      ) : (
        <>
          {/* Metric Summary KPI Cards */}
          <div className={`grid grid-cols-2 gap-3 ${hasDefectPredictions ? 'sm:grid-cols-5' : 'sm:grid-cols-4'}`}>
            <Card>
              <div className="text-xs text-ink-400">Total Modules / Classes</div>
              <div className="mt-1.5 font-mono text-2xl font-bold tracking-tight text-ink-50">
                {summary.total_modules}
              </div>
              <div className="mt-1 text-[11px] text-ink-500">Extracted declarations</div>
            </Card>

            <Card>
              <div className="text-xs text-ink-400">Total Physical LOC</div>
              <div className="mt-1.5 font-mono text-2xl font-bold tracking-tight text-ink-50">
                {Number(summary.total_loc).toLocaleString()}
              </div>
              <div className="mt-1 text-[11px] text-ink-500">Across scanned files</div>
            </Card>

            <Card>
              <div className="text-xs text-ink-400">Peak Complexity</div>
              <div className="mt-1.5 font-mono text-2xl font-bold tracking-tight text-iris-300">
                {summary.max_cc}
              </div>
              <div className="mt-1 text-[11px] text-ink-500">Highest branch decision count</div>
            </Card>

            <Card>
              <div className="text-xs text-ink-400">Average Complexity</div>
              <div className="mt-1.5 font-mono text-2xl font-bold tracking-tight text-ink-100">
                {summary.avg_cc}
              </div>
              <div className="mt-1 text-[11px] text-ink-500">McCabe CC per routine</div>
            </Card>

            {hasDefectPredictions && (
              <Card>
                <div className="text-xs text-ink-400">Defect Risk Screening</div>
                <div className="mt-1.5 font-mono text-2xl font-bold tracking-tight text-danger">
                  {summary.high_risk_count ?? 0} High
                </div>
                <div className="mt-1 text-[11px] text-ink-500">
                  Threshold 0.1151 ({summary.high_risk_percentage ?? 0}%)
                </div>
              </Card>
            )}
          </div>

          {/* Explorer Table Card */}
          <Card
            title="Software Modules & Extracted Metrics"
            description="Class-level and file-level metrics computed via static AST parsing. Click Inspect on any module to review all metrics with exact formulas."
          >
            {/* Search, Filter & Sort Bar */}
            <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <form onSubmit={handleSearchSubmit} className="relative flex-1 sm:max-w-xs">
                <label htmlFor={searchInputId} className="sr-only">
                  Search module path
                </label>
                <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-ink-400" />
                <input
                  id={searchInputId}
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search class or file path…"
                  className="w-full rounded-lg border border-ink-700 bg-ink-850 py-2 pl-9 pr-3 text-xs text-ink-100 placeholder-ink-500 transition-colors focus:border-iris-400 focus:outline-none focus:ring-1 focus:ring-iris-400"
                />
              </form>

              <div className="flex flex-wrap items-center gap-2">
                <div className="flex items-center gap-1.5 text-xs text-ink-400">
                  <SlidersHorizontal className="h-3.5 w-3.5" />
                  <label htmlFor={typeSelectId} className="sr-only">
                    Module Type
                  </label>
                  <select
                    id={typeSelectId}
                    value={moduleType}
                    onChange={(e) => {
                      setModuleType(e.target.value)
                      setCurrentPage(1)
                    }}
                    className="rounded-lg border border-ink-700 bg-ink-850 px-2.5 py-1.5 text-xs text-ink-200 focus:border-iris-400 focus:outline-none"
                  >
                    <option value="">All Types</option>
                    <option value="class">Class</option>
                    <option value="file">File / Module</option>
                  </select>
                </div>

                <div className="flex items-center gap-1.5 text-xs text-ink-400">
                  <label htmlFor={sortSelectId} className="sr-only">
                    Sort by
                  </label>
                  <select
                    id={sortSelectId}
                    value={sortBy}
                    onChange={(e) => {
                      setSortBy(e.target.value)
                      setCurrentPage(1)
                    }}
                    className="rounded-lg border border-ink-700 bg-ink-850 px-2.5 py-1.5 text-xs text-ink-200 focus:border-iris-400 focus:outline-none"
                  >
                    <option value="loc_desc">LOC (High to Low)</option>
                    <option value="loc_asc">LOC (Low to High)</option>
                    <option value="cc_desc">Complexity (High to Low)</option>
                    <option value="name_asc">Name (A to Z)</option>
                    <option value="name_desc">Name (Z to A)</option>
                  </select>
                </div>

                <div className="flex items-center gap-1.5 text-xs text-ink-400">
                  <label htmlFor={pageSizeSelectId} className="sr-only">
                    Page size
                  </label>
                  <select
                    id={pageSizeSelectId}
                    value={pageSize}
                    onChange={(e) => {
                      setPageSize(Number(e.target.value))
                      setCurrentPage(1)
                    }}
                    className="rounded-lg border border-ink-700 bg-ink-850 px-2 py-1.5 text-xs text-ink-200 focus:border-iris-400 focus:outline-none"
                  >
                    <option value="25">25 / page</option>
                    <option value="50">50 / page</option>
                    <option value="100">100 / page</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Modules Table */}
            {isLoading ? (
              <div className="flex flex-col items-center py-12" aria-busy="true">
                <LoaderCircle className="h-6 w-6 animate-spin text-iris-300" />
                <p className="mt-2 text-xs text-ink-400">Loading extracted modules…</p>
              </div>
            ) : !modulesData?.results || modulesData.results.length === 0 ? (
              <EmptyState
                icon={FileCode2}
                title="No modules match current filter"
                description="Try clearing your search query or changing the type filter."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-ink-800 bg-ink-850/50 text-ink-400">
                      <th scope="col" className="px-4 py-3 font-medium">Module / Class</th>
                      <th scope="col" className="px-3 py-3 font-medium">Type</th>
                      <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">LOC</th>
                      <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">SLOC</th>
                      {isJava ? (
                        <>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Methods</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">NPM</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Max CC</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Avg CC</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">AMC</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">CBO (approx)</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">DIT / NOC</th>
                        </>
                      ) : (
                        <>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Methods</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Funcs</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Classes</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Max CC</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Avg CC</th>
                          <th scope="col" className="px-3 py-3 text-right font-medium tabular-nums">Imports</th>
                        </>
                      )}
                      {hasDefectPredictions && (
                        <th scope="col" className="px-3 py-3 text-right font-medium">Defect Risk</th>
                      )}
                      <th scope="col" className="px-4 py-3 text-right font-medium">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-ink-800/60">
                    {modulesData.results.map((mod) => {
                      const m = mod.metrics || {}
                      return (
                        <tr key={mod.id} className="transition-colors hover:bg-ink-850/40">
                          <td className="px-4 py-3">
                            <div className="font-mono font-medium text-ink-100 truncate max-w-xs sm:max-w-md" title={mod.module_path}>
                              {mod.module_path}
                            </div>
                          </td>
                          <td className="px-3 py-3">
                            <span className="inline-flex rounded border border-ink-700 bg-ink-850 px-1.5 py-0.5 text-[10px] uppercase font-semibold text-ink-300">
                              {mod.module_type}
                            </span>
                          </td>
                          <td className="px-3 py-3 text-right tabular-nums text-ink-200">
                            {m.loc ?? m.python_loc ?? 0}
                          </td>
                          <td className="px-3 py-3 text-right tabular-nums text-ink-300">
                            {m.sloc ?? m.python_sloc ?? 0}
                          </td>
                          {isJava ? (
                            <>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-200">{m.methods ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-300">{m.npm ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums font-semibold text-iris-300">{m.max_cc ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-300">{m.avg_cc ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-300">{m.amc ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-300">{m.cbo_approx ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-400">
                                {m.dit_local ?? 1} / {m.noc_local ?? 0}
                              </td>
                            </>
                          ) : (
                            <>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-200">{m.python_methods ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-300">{m.python_functions ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-300">{m.python_classes ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums font-semibold text-warn">{m.python_max_cc ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-300">{m.python_avg_cc ?? 0}</td>
                              <td className="px-3 py-3 text-right tabular-nums text-ink-400">{m.python_imports ?? 0}</td>
                            </>
                          )}
                          {hasDefectPredictions && (
                            <td className="px-3 py-3 text-right">
                              {mod.risk_score !== undefined && mod.risk_score !== null ? (
                                mod.risk_class === 'high_risk' || mod.risk_score >= 0.1151 ? (
                                  <span className="inline-flex items-center rounded-full border border-danger/30 bg-danger/10 px-2 py-0.5 text-[10px] font-semibold text-danger">
                                    High ({Number(mod.risk_score).toFixed(4)})
                                  </span>
                                ) : (
                                  <span className="inline-flex items-center rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-400">
                                    Low ({Number(mod.risk_score).toFixed(4)})
                                  </span>
                                )
                              ) : (
                                <span className="text-ink-500 text-[10px]">—</span>
                              )}
                            </td>
                          )}
                          <td className="px-4 py-3 text-right">
                            <button
                              type="button"
                              onClick={() => setInspectedModule(mod)}
                              className="rounded px-2.5 py-1 text-xs text-iris-300 hover:bg-iris-400/10 hover:text-iris-200"
                            >
                              Inspect
                            </button>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}

            {/* Pagination Controls */}
            {modulesData && modulesData.total_pages > 1 && (
              <div className="mt-4 flex flex-col items-center justify-between gap-3 border-t border-ink-800/80 pt-4 sm:flex-row">
                <div className="text-xs text-ink-400">
                  Showing {(modulesData.page - 1) * modulesData.page_size + 1} to{' '}
                  {Math.min(modulesData.page * modulesData.page_size, modulesData.count)} of{' '}
                  <span className="font-semibold text-ink-200">{modulesData.count}</span> modules
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    disabled={modulesData.page <= 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-ink-700 bg-ink-850 text-ink-300 hover:bg-ink-800 disabled:opacity-40"
                    aria-label="Previous page"
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </button>
                  <span className="px-2 text-xs font-medium text-ink-200">
                    Page {modulesData.page} of {modulesData.total_pages}
                  </span>
                  <button
                    type="button"
                    disabled={modulesData.page >= modulesData.total_pages}
                    onClick={() => setCurrentPage((p) => Math.min(modulesData.total_pages, p + 1))}
                    className="flex h-8 w-8 items-center justify-center rounded-lg border border-ink-700 bg-ink-850 text-ink-300 hover:bg-ink-800 disabled:opacity-40"
                    aria-label="Next page"
                  >
                    <ChevronRight className="h-4 w-4" />
                  </button>
                </div>
              </div>
            )}
          </Card>
        </>
      )}

      {/* Module Metric Inspection Drawer / Modal */}
      {inspectedModule && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink-950/80 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
        >
          <div className="relative max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-ink-700/80 bg-ink-900 p-6 shadow-2xl">
            <button
              type="button"
              onClick={() => setInspectedModule(null)}
              className="absolute right-4 top-4 rounded-lg p-1.5 text-ink-400 hover:bg-ink-800 hover:text-ink-100"
              aria-label="Close inspector"
            >
              <X className="h-5 w-5" />
            </button>

            <div>
              <p className="text-xs uppercase tracking-wider text-ink-400">
                Detailed Metric Inspection • {inspectedModule.module_type.toUpperCase()}
              </p>
              <h3 className="mt-1 font-mono text-base font-semibold text-ink-50 break-all">
                {inspectedModule.module_path}
              </h3>
            </div>

            {inspectedModule.risk_score !== undefined && inspectedModule.risk_score !== null && (
              <div className="mt-4 rounded-xl border border-iris-500/30 bg-iris-500/10 p-4">
                <div className="flex items-center justify-between">
                  <div className="text-xs font-semibold text-iris-200">
                    Experimental Defect Risk Prediction
                  </div>
                  <span
                    className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                      inspectedModule.risk_class === 'high_risk' || inspectedModule.risk_score >= 0.1151
                        ? 'border border-danger/30 bg-danger/20 text-danger'
                        : 'border border-emerald-500/30 bg-emerald-500/20 text-emerald-400'
                    }`}
                  >
                    {inspectedModule.risk_class === 'high_risk' || inspectedModule.risk_score >= 0.1151
                      ? 'High Defect Risk'
                      : 'Low Defect Risk'}
                  </span>
                </div>
                <div className="mt-2 flex items-baseline gap-4">
                  <div>
                    <span className="text-[11px] text-ink-400">Risk Score: </span>
                    <span className="font-mono text-sm font-bold text-ink-50">
                      {Number(inspectedModule.risk_score).toFixed(4)}
                    </span>
                  </div>
                  <div>
                    <span className="text-[11px] text-ink-400">Locked Threshold: </span>
                    <span className="font-mono text-xs text-ink-300">0.1151</span>
                  </div>
                </div>
                <p className="mt-1.5 text-[11px] text-ink-400">
                  Computed via CatBoostClassifier on 18 exact CKJM object-oriented metrics.
                </p>
              </div>
            )}

            <div className="mt-6 space-y-3">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                {Object.entries(inspectedModule.metrics || {}).map(([key, val]) => {
                  const def = metricDefs[key] || {
                    name: key,
                    category: 'Metric',
                    definition: 'Extracted source metric.',
                    approximate: false,
                  }
                  return (
                    <div
                      key={key}
                      className="rounded-xl border border-ink-800 bg-ink-850 p-3.5 transition-colors hover:border-ink-700"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-[11px] font-medium uppercase tracking-wider text-ink-400">
                          {def.category}
                        </span>
                        {def.approximate && (
                          <span className="rounded bg-warn/15 px-1.5 py-0.2 text-[10px] font-medium text-warn">
                            Approximate
                          </span>
                        )}
                      </div>
                      <div className="mt-1 flex items-baseline justify-between gap-2">
                        <span className="text-xs font-semibold text-ink-100">{def.name}</span>
                        <span className="font-mono text-base font-bold text-iris-300">
                          {val}
                        </span>
                      </div>
                      <p className="mt-1.5 text-[11px] leading-relaxed text-ink-400">
                        {def.definition}
                      </p>
                    </div>
                  )
                })}
              </div>
            </div>

            <div className="mt-6 flex justify-end">
              <Button variant="secondary" onClick={() => setInspectedModule(null)}>
                Close Inspector
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
