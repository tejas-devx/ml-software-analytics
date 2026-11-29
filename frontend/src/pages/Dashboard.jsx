import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertCircle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  CircleAlert,
  Code2,
  FileCode2,
  FileSpreadsheet,
  FileText,
  FolderArchive,
  Layers,
  LoaderCircle,
  Play,
  RotateCcw,
  Upload,
} from 'lucide-react'
import { getDashboardSummary } from '../api/projects'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import PageHeader from '../components/ui/PageHeader'

function formatDate(isoString) {
  if (!isoString) return 'Never'
  try {
    const d = new Date(isoString)
    return d.toLocaleDateString(undefined, {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return isoString
  }
}

function LanguageBadge({ language }) {
  const lang = (language || '').toLowerCase()
  if (lang === 'java') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-iris-400/30 bg-iris-400/10 px-2 py-0.5 text-[11px] font-medium text-iris-300">
        <Code2 className="h-3 w-3" />
        Java
      </span>
    )
  }
  if (lang === 'python') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-warn/30 bg-warn/10 px-2 py-0.5 text-[11px] font-medium text-warn">
        <Code2 className="h-3 w-3" />
        Python
      </span>
    )
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full border border-ink-600 bg-ink-850 px-2 py-0.5 text-[11px] font-medium text-ink-300">
      Other
    </span>
  )
}

function ScanStatusBadge({ status, modulesCount }) {
  if (status === 'completed') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
        <CheckCircle2 className="h-3 w-3" />
        Scanned ({modulesCount || 0} modules)
      </span>
    )
  }
  if (status === 'running') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-iris-400/30 bg-iris-400/10 px-2 py-0.5 text-[11px] font-medium text-iris-300">
        <LoaderCircle className="h-3 w-3 animate-spin" />
        Scanning…
      </span>
    )
  }
  if (status === 'pending') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300">
        <LoaderCircle className="h-3 w-3 animate-spin" />
        Pending…
      </span>
    )
  }
  if (status === 'failed') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-danger/30 bg-danger/10 px-2 py-0.5 text-[11px] font-medium text-danger">
        <CircleAlert className="h-3 w-3" />
        Scan Failed
      </span>
    )
  }
  if (status === 'unsupported') {
    return (
      <span className="inline-flex rounded-full border border-ink-700 bg-ink-850 px-2 py-0.5 text-[11px] font-medium text-ink-400">
        Unsupported
      </span>
    )
  }
  return (
    <span className="inline-flex rounded-full border border-ink-700 bg-ink-850 px-2 py-0.5 text-[11px] text-ink-400">
      Unscanned
    </span>
  )
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState('')
  const [refreshTrigger, setRefreshTrigger] = useState(0)

  useEffect(() => {
    let ignore = false
    getDashboardSummary()
      .then((res) => {
        if (!ignore) {
          setData(res)
          setIsLoading(false)
        }
      })
      .catch((err) => {
        if (!ignore) {
          setError(err.message || 'Failed to load dashboard summary.')
          setIsLoading(false)
        }
      })
    return () => {
      ignore = true
    }
  }, [refreshTrigger])

  function handleRefresh() {
    setIsLoading(true)
    setError('')
    setRefreshTrigger((prev) => prev + 1)
  }

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-24" aria-busy="true">
        <LoaderCircle className="h-8 w-8 animate-spin text-iris-300" />
        <p className="mt-4 text-sm font-medium text-ink-200">Loading analytics dashboard…</p>
        <p className="mt-1 text-xs text-ink-400">Aggregating portfolio metrics and codebase scans.</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="space-y-6">
        <PageHeader
          title="Software Project Analytics Dashboard"
          description="Unified portfolio overview of managed repositories, extracted code metrics, branching complexity, and defect screening."
        />
        <div
          role="alert"
          className="flex items-start gap-3 rounded-2xl border border-danger/40 bg-danger/10 p-5 text-xs text-danger"
        >
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
          <div className="flex-1">
            <h3 className="font-semibold text-danger">Dashboard Aggregation Error</h3>
            <p className="mt-1 leading-relaxed text-ink-300">{error}</p>
            <div className="mt-4">
              <Button variant="secondary" icon={RotateCcw} onClick={handleRefresh}>
                Retry Loading
              </Button>
            </div>
          </div>
        </div>
      </div>
    )
  }

  const portfolio = data?.portfolio || {
    total_projects: 0,
    scanned_projects: 0,
    unscanned_projects: 0,
    language_distribution: { java: 0, python: 0, other: 0 },
  }
  const metrics = data?.metrics_summary || {
    total_modules: 0,
    java_classes_count: 0,
    python_modules_count: 0,
    total_loc: 0,
    java_loc: 0,
    python_loc: 0,
    peak_cyclomatic_complexity: 0,
    avg_cyclomatic_complexity: 0,
  }
  const highComplexityClasses = data?.high_complexity_classes || []
  const recentProjects = data?.recent_projects || []

  return (
    <div className="space-y-8">
      {/* Page Header */}
      <PageHeader
        title="Software Project Analytics Dashboard"
        description="Unified portfolio overview of managed repositories, extracted code metrics, branching complexity, and defect screening."
        actions={
          <div className="flex items-center gap-2">
            <Button variant="secondary" icon={RotateCcw} onClick={handleRefresh}>
              Refresh
            </Button>
            <Link to="/projects">
              <Button variant="primary" icon={FolderArchive}>
                Import Project
              </Button>
            </Link>
          </div>
        }
      />

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {/* KPI 1: Total Managed Projects */}
        <Card>
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-ink-400">Total Projects</span>
            <FolderArchive className="h-4 w-4 text-iris-300" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold tracking-tight text-ink-50">
            {portfolio.total_projects}
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-ink-400">
            <span>
              <strong className="text-emerald-400">{portfolio.scanned_projects}</strong> scanned
            </span>
            <span>•</span>
            <span>
              <strong className="text-ink-300">{portfolio.unscanned_projects}</strong> unscanned
            </span>
          </div>
          <div className="mt-2 flex items-center gap-2 border-t border-ink-800/80 pt-2 text-[11px] text-ink-500">
            <span>Java: {portfolio.language_distribution.java}</span>
            <span>•</span>
            <span>Python: {portfolio.language_distribution.python}</span>
          </div>
        </Card>

        {/* KPI 2: Total Scanned Modules */}
        <Card>
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-ink-400">Scanned Modules</span>
            <Layers className="h-4 w-4 text-iris-300" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold tracking-tight text-ink-50">
            {metrics.total_modules}
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-ink-400">
            <span>Java: {metrics.java_classes_count} classes</span>
            <span>•</span>
            <span>Python: {metrics.python_modules_count} mods</span>
          </div>
          <div className="mt-2 border-t border-ink-800/80 pt-2 text-[11px] text-ink-500">
            Across latest completed runs
          </div>
        </Card>

        {/* KPI 3: Total Code Volume (LOC) */}
        <Card>
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-ink-400">Total Code Volume</span>
            <FileCode2 className="h-4 w-4 text-iris-300" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold tracking-tight text-ink-50">
            {Number(metrics.total_loc).toLocaleString()}
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-ink-400">
            <span>Java: {Number(metrics.java_loc).toLocaleString()}</span>
            <span>•</span>
            <span>Python: {Number(metrics.python_loc).toLocaleString()}</span>
          </div>
          <div className="mt-2 border-t border-ink-800/80 pt-2 text-[11px] text-ink-500">
            Physical lines of source code
          </div>
        </Card>

        {/* KPI 4: Peak Cyclomatic Complexity */}
        <Card>
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-ink-400">Peak Complexity</span>
            <BarChart3 className="h-4 w-4 text-iris-300" />
          </div>
          <div className="mt-2 font-mono text-3xl font-bold tracking-tight text-iris-300">
            {metrics.peak_cyclomatic_complexity}
          </div>
          <div className="mt-2 flex items-center justify-between text-xs text-ink-400">
            <span>Avg: {metrics.avg_cyclomatic_complexity} CC/method</span>
          </div>
          <div className="mt-2 border-t border-ink-800/80 pt-2 text-[11px] text-ink-500">
            McCabe independent branch paths
          </div>
        </Card>
      </div>

      {/* Quick Actions Hub */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Link
          to="/projects"
          className="group rounded-xl border border-ink-700/60 bg-ink-900 p-5 shadow-[inset_0_1px_0_0_rgb(255_255_255/0.04)] transition-all hover:border-iris-400/50 hover:bg-ink-850"
        >
          <div className="flex items-center justify-between">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-iris-400/10 text-iris-300 ring-1 ring-iris-400/20">
              <FolderArchive className="h-5 w-5" />
            </div>
            <ArrowRight className="h-4 w-4 text-ink-500 transition-transform group-hover:translate-x-1 group-hover:text-iris-300" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-ink-100 group-hover:text-ink-50">
            Project Intake & GitHub Import
          </h3>
          <p className="mt-1 text-xs leading-relaxed text-ink-400">
            Import public GitHub repositories or upload ZIP archives for sandboxed static AST metric extraction.
          </p>
        </Link>

        <Link
          to="/analysis"
          className="group rounded-xl border border-ink-700/60 bg-ink-900 p-5 shadow-[inset_0_1px_0_0_rgb(255_255_255/0.04)] transition-all hover:border-iris-400/50 hover:bg-ink-850"
        >
          <div className="flex items-center justify-between">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/20">
              <FileSpreadsheet className="h-5 w-5" />
            </div>
            <ArrowRight className="h-4 w-4 text-ink-500 transition-transform group-hover:translate-x-1 group-hover:text-emerald-400" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-ink-100 group-hover:text-ink-50">
            CSV Defect Risk Analysis
          </h3>
          <p className="mt-1 text-xs leading-relaxed text-ink-400">
            Screen verified CK-metric benchmark matrices for defect risk using the CatBoost model at locked threshold 0.1151.
          </p>
        </Link>

        <Link
          to="/reports"
          className="group rounded-xl border border-ink-700/60 bg-ink-900 p-5 shadow-[inset_0_1px_0_0_rgb(255_255_255/0.04)] transition-all hover:border-iris-400/50 hover:bg-ink-850"
        >
          <div className="flex items-center justify-between">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-purple-500/10 text-purple-400 ring-1 ring-purple-500/20">
              <BarChart3 className="h-5 w-5" />
            </div>
            <ArrowRight className="h-4 w-4 text-ink-500 transition-transform group-hover:translate-x-1 group-hover:text-purple-400" />
          </div>
          <h3 className="mt-3 text-sm font-semibold text-ink-100 group-hover:text-ink-50">
            Audit Reports Hub
          </h3>
          <p className="mt-1 text-xs leading-relaxed text-ink-400">
            Review executive summaries, maintainability rankings, and print or export comprehensive PDF audit reports.
          </p>
        </Link>
      </div>

      {/* Two Column Layout: Recent Projects + Defect Screening Card */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Recent Managed Projects (2 cols on large screens) */}
        <div className="lg:col-span-2">
          <Card
            title="Managed Software Repositories"
            description="Recently registered and scanned codebases in your workspace."
            actions={
              <Link to="/projects" className="text-xs font-medium text-iris-300 hover:text-iris-200">
                View all projects →
              </Link>
            }
          >
            {recentProjects.length === 0 ? (
              <EmptyState
                icon={FolderArchive}
                title="No projects uploaded yet"
                description="Upload your first project ZIP archive to extract software engineering metrics."
                action={
                  <Link to="/projects">
                    <Button variant="primary" icon={Upload}>
                      Upload Project Archive
                    </Button>
                  </Link>
                }
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-ink-800 bg-ink-850/50 text-ink-400">
                      <th scope="col" className="px-3 py-2.5 font-medium">Project Name</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Language</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Scan Status</th>
                      <th scope="col" className="px-3 py-2.5 font-medium">Last Scanned</th>
                      <th scope="col" className="px-3 py-2.5 text-right font-medium">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-ink-800/60">
                    {recentProjects.map((p) => (
                      <tr key={p.id} className="transition-colors hover:bg-ink-850/40">
                        <td className="px-3 py-2.5 font-medium text-ink-100">
                          <div className="truncate max-w-xs">
                            {p.scan_status === 'completed' ? (
                              <Link
                                to={`/projects/${p.id}/metrics`}
                                className="hover:text-iris-300 hover:underline transition-colors"
                                title={`View metrics for ${p.name}`}
                              >
                                {p.name}
                              </Link>
                            ) : (
                              <Link
                                to="/projects"
                                className="hover:text-iris-300 hover:underline transition-colors"
                                title={`Manage ${p.name}`}
                              >
                                {p.name}
                              </Link>
                            )}
                          </div>
                          <div className="font-mono text-[10px] text-ink-500">ID: {p.id}</div>
                        </td>
                        <td className="px-3 py-2.5">
                          <LanguageBadge language={p.primary_language} />
                        </td>
                        <td className="px-3 py-2.5">
                          <ScanStatusBadge status={p.scan_status} modulesCount={p.modules_count} />
                        </td>
                        <td className="px-3 py-2.5 text-ink-400">
                          {p.last_scanned_at ? (
                            formatDate(p.last_scanned_at)
                          ) : (
                            <span className="text-ink-500 italic">Never</span>
                          )}
                        </td>
                        <td className="px-3 py-2.5 text-right">
                          {p.scan_status === 'completed' ? (
                            <div className="flex items-center justify-end gap-1.5">
                              <Link
                                to={`/projects/${p.id}/metrics`}
                                className="inline-flex items-center gap-1 rounded bg-iris-400/15 px-2 py-1 text-[11px] font-semibold text-iris-300 hover:bg-iris-400/25"
                              >
                                <BarChart3 className="h-3 w-3" />
                                Metrics
                              </Link>
                              <Link
                                to={`/reports?project=${p.id}`}
                                className="inline-flex items-center gap-1 rounded border border-ink-700 bg-ink-850 px-2 py-1 text-[11px] font-semibold text-ink-300 hover:border-iris-400/40 hover:text-iris-300"
                              >
                                <FileText className="h-3 w-3" />
                                Report
                              </Link>
                            </div>
                          ) : (
                            <Link
                              to="/projects"
                              className="text-xs text-ink-400 hover:text-ink-200"
                            >
                              Manage
                            </Link>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>

        {/* Defect Screening Snapshot Card (Requirement 10) */}
        <div>
          <Card
            title="Defect Screening Status"
            description="Machine learning-based defect prediction pipeline summary."
          >
            <div className="space-y-4">
              <div className="rounded-xl border border-ink-800 bg-ink-850/60 p-4">
                <div className="flex items-center gap-2">
                  <span className="flex h-2 w-2 rounded-full bg-iris-400 animate-pulse" />
                  <span className="text-xs font-semibold text-ink-100">CatBoost Predictor</span>
                </div>
                <div className="mt-2 text-xs text-ink-400">
                  <span>Decision Threshold: </span>
                  <span className="font-mono font-medium text-ink-200">0.1151</span>
                </div>
                <div className="mt-1 text-[11px] text-ink-500">
                  Calibrated on PROMISE benchmark for class imbalance.
                </div>
              </div>

              {/* Batch analysis status (conditional on data availability) */}
              {data?.defect_analysis_summary ? (
                <div className="rounded-xl border border-ink-800 bg-ink-850/60 p-4 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-ink-400">Total Modules Scored</span>
                    <span className="font-mono font-bold text-ink-100">
                      {data.defect_analysis_summary.total_modules || 0}
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-xs">
                    <span className="text-ink-400">High Risk Modules</span>
                    <span className="font-mono font-bold text-danger">
                      {data.defect_analysis_summary.high_risk_modules || 0}
                    </span>
                  </div>
                  <div className="mt-3 pt-2 border-t border-ink-800 text-right">
                    <Link to="/analysis" className="text-xs font-medium text-iris-300 hover:text-iris-200">
                      Open CSV Analysis →
                    </Link>
                  </div>
                </div>
              ) : (
                <div className="rounded-xl border border-dashed border-ink-700/80 bg-ink-900 p-4 text-center">
                  <FileSpreadsheet className="mx-auto h-8 w-8 text-ink-500" />
                  <h4 className="mt-2 text-xs font-semibold text-ink-200">
                    No Persisted Batch Analysis
                  </h4>
                  <p className="mt-1 text-[11px] leading-relaxed text-ink-400">
                    Batch defect predictions run on verified CSV metric matrices and are not persisted to the database. Run an analysis to inspect class-level probabilities.
                  </p>
                  <div className="mt-4">
                    <Link to="/analysis">
                      <Button variant="secondary" icon={Play} className="w-full text-xs">
                        Run CSV Analysis
                      </Button>
                    </Link>
                  </div>
                </div>
              )}


            </div>
          </Card>
        </div>
      </div>

      {/* High-Complexity Classes Section (Requirement 8) */}
      <Card
        title="High-Complexity Code Radar"
        description="Top classes and modules exhibiting high McCabe Cyclomatic Complexity across latest scanned repositories."
      >


        {highComplexityClasses.length === 0 ? (
          <EmptyState
            icon={FileCode2}
            title="No complexity metrics available"
            description="Scan a software repository to extract method branching and cyclomatic complexity metrics."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-ink-800 bg-ink-850/50 text-ink-400">
                  <th scope="col" className="px-3 py-2.5 font-medium">Class / Module Path</th>
                  <th scope="col" className="px-3 py-2.5 font-medium">Project</th>
                  <th scope="col" className="px-3 py-2.5 font-medium">Language</th>
                  <th scope="col" className="px-3 py-2.5 font-medium">Complexity Metric</th>
                  <th scope="col" className="px-3 py-2.5 text-right font-medium tabular-nums">Peak CC</th>
                  <th scope="col" className="px-3 py-2.5 text-right font-medium tabular-nums">LOC</th>
                  <th scope="col" className="px-3 py-2.5 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-800/60">
                {highComplexityClasses.map((cls, idx) => (
                  <tr key={`${cls.project_id}-${cls.module_id || idx}`} className="transition-colors hover:bg-ink-850/40">
                    <td className="px-3 py-2.5">
                      <div className="font-mono font-medium text-ink-100 truncate max-w-xs sm:max-w-md" title={cls.module_path}>
                        {cls.module_path}
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-ink-300">
                      <Link
                        to={`/projects/${cls.project_id}/metrics`}
                        className="hover:text-iris-300 hover:underline transition-colors"
                        title={`View metrics for ${cls.project_name}`}
                      >
                        {cls.project_name}
                      </Link>
                    </td>
                    <td className="px-3 py-2.5">
                      <LanguageBadge language={cls.primary_language} />
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-mono text-[11px] font-semibold text-ink-200">
                        {cls.complexity_metric}
                      </div>
                      <div className="text-[10px] text-ink-500">
                        {cls.primary_language === 'python' ? 'Python AST McCabe CC' : 'Java Method McCabe CC'}
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono font-bold text-iris-300 tabular-nums">
                      {Number(cls.complexity_value).toLocaleString(undefined, { maximumFractionDigits: 1 })}
                    </td>
                    <td className="px-3 py-2.5 text-right font-mono text-ink-300 tabular-nums">
                      {Number(cls.loc).toLocaleString()}
                    </td>
                    <td className="px-3 py-2.5 text-right">
                      <Link
                        to={`/projects/${cls.project_id}/metrics`}
                        className="rounded px-2 py-1 text-xs text-iris-300 hover:bg-iris-400/10 hover:text-iris-200"
                      >
                        Inspect
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}
