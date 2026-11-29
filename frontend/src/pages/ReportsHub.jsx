import { useEffect, useId, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Code2,
  Download,
  FileJson,
  FileSpreadsheet,
  FolderArchive,
  Printer,
  Search,
  Shield,
  ShieldAlert,
  Sparkles,
} from 'lucide-react'
import { getProjectReport, listProjects } from '../api/projects'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import PageHeader from '../components/ui/PageHeader'
import {
  exportMetricsToCsv,
  exportReportToJson,
  downloadProjectMetricsFromBackend,
  downloadProjectMlScreenedCsvFromBackend,
} from '../lib/exportMetrics'

export default function ReportsHub() {
  const [searchParams, setSearchParams] = useSearchParams()
  const initialProjectId = searchParams.get('project')

  const [projectsList, setProjectsList] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState(initialProjectId || '')
  const [reportData, setReportData] = useState(null)
  const [isLoadingProjects, setIsLoadingProjects] = useState(true)
  const [isLoadingReport, setIsLoadingReport] = useState(false)
  const [reportError, setReportError] = useState(null)

  // Expandable secondary section state
  const [showGlossary, setShowGlossary] = useState(false)

  // Web view table filter & search
  const [moduleSearch, setModuleSearch] = useState('')
  const [activeTab, setActiveTab] = useState('priority') // 'priority' | 'all'
  const [page, setPage] = useState(1)
  const pageSize = 20
  const searchInputId = useId()

  // Fetch list of projects on mount
  useEffect(() => {
    let ignore = false
    listProjects()
      .then((data) => {
        if (!ignore) {
          const list = Array.isArray(data) ? data : []
          setProjectsList(list)
          setIsLoadingProjects(false)

          // If no project in URL and projects exist, default to the first project
          if (!initialProjectId && list.length > 0) {
            setSelectedProjectId(String(list[0].id))
          }
        }
      })
      .catch((err) => {
        if (!ignore) {
          setIsLoadingProjects(false)
          setReportError(err.message || 'Failed to load project list.')
        }
      })

    return () => {
      ignore = true
    }
  }, [initialProjectId])

  // Sync selected project with URL query param
  useEffect(() => {
    if (selectedProjectId) {
      setSearchParams({ project: selectedProjectId }, { replace: true })
    }
  }, [selectedProjectId, setSearchParams])

  // Fetch report when selectedProjectId changes
  useEffect(() => {
    if (!selectedProjectId) {
      return
    }

    let ignore = false
    queueMicrotask(() => {
      if (!ignore) {
        setIsLoadingReport(true)
        setReportError(null)
        setModuleSearch('')
        setPage(1)
      }
    })

    getProjectReport(selectedProjectId)
      .then((data) => {
        if (!ignore) {
          setReportData(data)
          setIsLoadingReport(false)
        }
      })
      .catch((err) => {
        if (!ignore) {
          setReportError(err.message || 'Failed to load project audit report.')
          setIsLoadingReport(false)
        }
      })

    return () => {
      ignore = true
    }
  }, [selectedProjectId])

  function handleProjectChange(newId) {
    setSelectedProjectId(newId)
  }

  async function handleExportCsv() {
    if (!reportData) return
    try {
      await downloadProjectMetricsFromBackend(selectedProjectId, reportData.project_name)
    } catch {
      try {
        exportMetricsToCsv(reportData, reportData.project_name)
      } catch (err) {
        alert(err.message)
      }
    }
  }

  async function handleExportMlCsv() {
    if (!reportData) return
    try {
      await downloadProjectMlScreenedCsvFromBackend(selectedProjectId, reportData.project_name)
    } catch (err) {
      alert(err.message)
    }
  }

  function handleExportJson() {
    if (!reportData) return
    try {
      exportReportToJson(reportData, reportData.project_name)
    } catch (err) {
      alert(err.message)
    }
  }

  function handlePrint() {
    window.print()
  }

  const isJava = reportData?.primary_language === 'java'
  const isPython = reportData?.primary_language === 'python'
  const hasModules = Boolean(reportData?.is_scanned && reportData?.modules_count > 0)
  const isMlScreened = Boolean(reportData?.defect_screening?.performed)

  // Filter modules for all modules view
  const allModules = useMemo(() => reportData?.all_modules || [], [reportData?.all_modules])
  const filteredModules = useMemo(() => {
    if (!moduleSearch.trim()) return allModules
    const q = moduleSearch.toLowerCase()
    return allModules.filter((m) => (m.module_path || '').toLowerCase().includes(q))
  }, [allModules, moduleSearch])

  const totalPages = Math.ceil(filteredModules.length / pageSize) || 1
  const paginatedModules = useMemo(() => {
    const start = (page - 1) * pageSize
    return filteredModules.slice(start, start + pageSize)
  }, [filteredModules, page, pageSize])

  const highComplexityList = reportData?.high_complexity_modules || []

  return (
    <div className="space-y-6">
      {/* Page Header (Web only, hidden when printing) */}
      <div className="print:hidden">
        <PageHeader
          title="Project Quality & Risk Reports Hub"
          description="Decision-focused software engineering audit reports. Review architectural health, complexity hot-spots, and export publication-ready assessment reports."
          actions={
            <div className="flex flex-wrap items-center gap-2">
              {isMlScreened && (
                <Button
                  variant="secondary"
                  icon={Download}
                  onClick={handleExportMlCsv}
                  disabled={isLoadingReport}
                  title="Download 18-feature model-screened CSV with defect risk predictions"
                >
                  Export ML CSV
                </Button>
              )}
              <Button
                variant="secondary"
                icon={Download}
                onClick={handleExportCsv}
                disabled={!hasModules || isLoadingReport}
                title="Download extracted structural metrics CSV"
              >
                Export Metrics CSV
              </Button>
              <Button
                variant="secondary"
                icon={FileJson}
                onClick={handleExportJson}
                disabled={!reportData || isLoadingReport}
                title="Download structured report data as JSON"
              >
                Export JSON
              </Button>
              <Button
                variant="primary"
                icon={Printer}
                onClick={handlePrint}
                disabled={!reportData || isLoadingReport}
                title="Print report or save to PDF"
              >
                Print / Save PDF
              </Button>
            </div>
          }
        />
      </div>

      {/* Project Selector Bar (Web only, hidden when printing) */}
      <div className="flex flex-col gap-3 rounded-xl border border-ink-800 bg-ink-900/60 p-4 sm:flex-row sm:items-center sm:justify-between print:hidden">
        <div className="flex flex-wrap items-center gap-3">
          <label htmlFor="report-project-selector" className="text-xs font-semibold uppercase tracking-wider text-ink-300">
            Active Project:
          </label>
          <select
            id="report-project-selector"
            value={selectedProjectId}
            onChange={(e) => handleProjectChange(e.target.value)}
            disabled={isLoadingProjects || projectsList.length === 0}
            className="rounded-lg border border-ink-700 bg-ink-950 px-3 py-1.5 text-xs font-medium text-ink-100 shadow-sm focus:border-iris-400 focus:outline-none"
          >
            {projectsList.length === 0 ? (
              <option value="">No projects registered</option>
            ) : (
              projectsList.map((p) => (
                <option key={p.id} value={p.id}>
                  #{p.id} — {p.name} ({p.primary_language || 'unspecified'})
                </option>
              ))
            )}
          </select>
        </div>

        {reportData && (
          <div className="flex flex-wrap items-center gap-3 text-xs text-ink-400">
            <span
              className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-medium ${
                reportData.is_scanned
                  ? 'border border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                  : 'border border-warn/30 bg-warn/10 text-warn'
              }`}
            >
              {reportData.is_scanned ? <CheckCircle2 className="h-3 w-3" /> : <AlertTriangle className="h-3 w-3" />}
              {reportData.scan_status === 'completed' ? 'Scan Completed' : reportData.scan_status}
            </span>
            {reportData.last_scanned_at && (
              <span className="hidden text-ink-400 sm:inline">
                Scanned: {new Date(reportData.last_scanned_at).toLocaleDateString()}
              </span>
            )}
            <Link
              to={`/projects/${reportData.project_id}/metrics`}
              className="inline-flex items-center gap-1 font-semibold text-iris-400 hover:text-iris-300 hover:underline"
            >
              <BarChart3 className="h-3.5 w-3.5" />
              Metrics Explorer
            </Link>
          </div>
        )}
      </div>

      {/* Loading State */}
      {isLoadingReport && (
        <div className="flex flex-col items-center justify-center py-16 text-center print:hidden">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-iris-500 border-t-transparent" />
          <p className="mt-3 text-sm text-ink-300">Generating project audit report…</p>
        </div>
      )}

      {/* Error Banner */}
      {!isLoadingReport && reportError && (
        <div className="rounded-xl border border-danger/30 bg-danger/10 p-4 text-xs text-danger print:hidden">
          <p className="font-semibold">Unable to load project report</p>
          <p className="mt-1 text-ink-300">{reportError}</p>
        </div>
      )}

      {/* Empty State: No Projects */}
      {!isLoadingReport && !reportError && projectsList.length === 0 && (
        <Card className="print:hidden">
          <EmptyState
            icon={FolderArchive}
            title="No Projects Available"
            description="Upload a ZIP archive or import a GitHub repository to generate software quality reports."
            action={
              <Link to="/projects">
                <Button variant="primary">Import Project</Button>
              </Link>
            }
          />
        </Card>
      )}

      {/* Main Report Container */}
      {!isLoadingReport && !reportError && reportData && (
        <div className="space-y-6 print:space-y-4 print:text-slate-900">
          {/* ================================================================
              EXECUTIVE PRINT HEADER (Strictly visible in Print / PDF export)
              ================================================================ */}
          <div className="hidden border-b-2 border-slate-900 pb-3 print:block print:break-inside-avoid">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-[10pt] font-semibold tracking-wider uppercase text-indigo-950">
                  Machine Learning-Based Software Project Analytics System
                </p>
                <h1 className="mt-1 text-xl font-bold tracking-tight text-slate-950">
                  Software Project Quality and Risk Assessment Report
                </h1>
              </div>
              <div className="text-right text-[8.5pt] text-slate-600">
                <p>Generated: <strong className="text-slate-900">{new Date().toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' })}</strong></p>
                <p>Status: <span className="font-semibold text-slate-900">{reportData.is_scanned ? 'Analyzed' : 'Unscanned'}</span></p>
              </div>
            </div>

            <div className="mt-2.5 flex flex-wrap items-center justify-between border-t border-slate-200 pt-2 text-[9pt] text-slate-700">
              <div className="flex items-center gap-3">
                <span>Project: <strong className="text-slate-950">{reportData.project_name}</strong></span>
                <span>•</span>
                <span>ID: <strong className="font-mono text-slate-900">#{reportData.project_id}</strong></span>
                <span>•</span>
                <span>Language: <strong className="capitalize text-slate-900">{reportData.primary_language || 'Other'}</strong></span>
              </div>
              <div>
                <span>Evaluation Method: <strong className="text-indigo-900 font-semibold">{isMlScreened ? 'CatBoost ML Defect Screening (Threshold: 0.1151)' : 'Static AST Structural Quality Assessment'}</strong></span>
              </div>
            </div>
          </div>

          {/* Rescan Notice (if applicable) */}
          {reportData.rescan_failed_notice && (
            <div className="rounded-xl border border-warn/30 bg-warn/10 p-4 text-xs text-warn print:border print:border-amber-300 print:bg-amber-50 print:text-amber-900 print:break-inside-avoid">
              <div className="flex items-start gap-2">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <p>{reportData.rescan_failed_notice}</p>
              </div>
            </div>
          )}

          {/* SECTION 1: Web Screen Header (Hidden when printing) */}
          <div className="rounded-2xl border border-ink-800 bg-gradient-to-br from-ink-900/90 to-ink-950 p-6 shadow-sm print:hidden">
            <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-2xl font-bold text-ink-50">
                    {reportData.project_name}
                  </h2>
                  <span className="rounded-md border border-ink-700 bg-ink-800 px-2 py-0.5 text-xs text-ink-300">
                    ID #{reportData.project_id}
                  </span>
                  {isJava && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-iris-500/30 bg-iris-500/10 px-2.5 py-0.5 text-xs font-semibold text-iris-300">
                      <Code2 className="h-3 w-3" /> Java Project
                    </span>
                  )}
                  {isPython && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-warn/30 bg-warn/10 px-2.5 py-0.5 text-xs font-semibold text-warn">
                      <Code2 className="h-3 w-3" /> Python Project
                    </span>
                  )}
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${
                      reportData.is_scanned
                        ? 'border border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                        : 'border border-warn/30 bg-warn/10 text-warn'
                    }`}
                  >
                    {reportData.is_scanned ? 'Analyzed' : 'Unscanned'}
                  </span>
                  {isMlScreened && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-purple-500/30 bg-purple-500/10 px-2.5 py-0.5 text-xs font-semibold text-purple-300">
                      <Shield className="h-3 w-3" /> CatBoost Defect Screened
                    </span>
                  )}
                </div>
                <p className="mt-1.5 text-xs text-ink-400">
                  Source Reference: <span className="font-mono text-ink-200">{reportData.source_reference || 'Uploaded archive'}</span>
                  {reportData.created_at && (
                    <> • Registered: {new Date(reportData.created_at).toLocaleDateString()}</>
                  )}
                </p>
              </div>

              <div className="flex items-center gap-3">
                <Link
                  to={`/projects/${reportData.project_id}/metrics`}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-iris-500 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-iris-600 transition-colors"
                >
                  <BarChart3 className="h-4 w-4" />
                  Metrics Explorer <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
            </div>
          </div>

          {/* Unscanned Notice */}
          {!reportData.is_scanned && (
            <Card title="Codebase Not Scanned">
              <div className="py-6 text-center">
                <AlertTriangle className="mx-auto h-8 w-8 text-warn" />
                <p className="mt-2 text-sm font-semibold text-ink-100">
                  {reportData.notice || 'This project has not completed a static code scan yet.'}
                </p>
                <p className="mt-1 text-xs text-ink-400">
                  Run metric extraction from the Project Explorer to populate the audit report.
                </p>
                <div className="mt-4 print:hidden">
                  <Link to={`/projects/${reportData.project_id}/metrics`}>
                    <Button variant="primary">Scan Codebase Now</Button>
                  </Link>
                </div>
              </div>
            </Card>
          )}

          {/* Scanned Project Audit Sections */}
          {reportData.is_scanned && (
            <>
              {/* SECTION 2: Executive Summary */}
              <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-5 shadow-sm print:border print:border-slate-300 print:bg-slate-50 print:p-3.5 print:break-inside-avoid">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-iris-400 print:text-indigo-900" />
                  <h3 className="text-xs font-bold uppercase tracking-wider text-ink-200 print:text-slate-900">
                    Executive Summary
                  </h3>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-ink-100 print:text-[9.5pt] print:leading-normal print:text-slate-800 font-normal">
                  {reportData.executive_summary ||
                    `The ${reportData.project_name} codebase contains ${reportData.summary?.total_modules || 0} analyzed modules totaling ${(reportData.summary?.total_loc || 0).toLocaleString()} lines of code. Average McCabe Cyclomatic Complexity is ${reportData.summary?.avg_cc || 0}, with a peak routine complexity of ${reportData.summary?.peak_cc || 0}.`}
                </p>
              </div>

              {/* SECTION 3: Key Metrics (Compact KPI Cards) */}
              <div className="space-y-3 print:space-y-2 print:break-inside-avoid">
                <h3 className="text-xs font-bold uppercase tracking-wider text-ink-400 print:text-slate-900">
                  Key Structural Metrics
                </h3>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 print:grid-cols-4 print:gap-2">
                  <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-4 print:border print:border-slate-300 print:bg-white print:p-2.5">
                    <p className="text-xs font-medium text-ink-400 print:text-[8pt] print:text-slate-600">
                      Scanned Modules
                    </p>
                    <p className="mt-1.5 text-2xl font-bold text-ink-50 print:mt-0.5 print:text-lg print:text-slate-950">
                      {reportData.summary?.total_modules || 0}
                    </p>
                    <p className="mt-1 text-[11px] text-ink-500 print:text-[7.5pt] print:text-slate-500">
                      {isJava ? 'Declared Java classes' : isPython ? 'Python files & classes' : 'Analyzed units'}
                    </p>
                  </div>

                  <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-4 print:border print:border-slate-300 print:bg-white print:p-2.5">
                    <p className="text-xs font-medium text-ink-400 print:text-[8pt] print:text-slate-600">
                      Total Code Volume (LOC)
                    </p>
                    <p className="mt-1.5 text-2xl font-bold text-ink-50 print:mt-0.5 print:text-lg print:text-slate-950">
                      {(reportData.summary?.total_loc || 0).toLocaleString()}
                    </p>
                    <p className="mt-1 text-[11px] text-ink-500 print:text-[7.5pt] print:text-slate-500">
                      Physical lines of code
                    </p>
                  </div>

                  <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-4 print:border print:border-slate-300 print:bg-white print:p-2.5">
                    <p className="text-xs font-medium text-ink-400 print:text-[8pt] print:text-slate-600">
                      Avg McCabe Complexity
                    </p>
                    <p className="mt-1.5 text-2xl font-bold text-ink-50 print:mt-0.5 print:text-lg print:text-slate-950">
                      {reportData.summary?.avg_cc || 0}
                    </p>
                    <p className="mt-1 text-[11px] text-ink-500 print:text-[7.5pt] print:text-slate-500">
                      Branching density per routine
                    </p>
                  </div>

                  <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-4 print:border print:border-slate-300 print:bg-white print:p-2.5">
                    <p className="text-xs font-medium text-ink-400 print:text-[8pt] print:text-slate-600">
                      Peak Routine Complexity
                    </p>
                    <p className="mt-1.5 text-2xl font-bold text-iris-300 print:mt-0.5 print:text-lg print:text-indigo-950">
                      {reportData.summary?.peak_cc || 0}
                    </p>
                    <p className="mt-1 text-[11px] text-ink-500 print:text-[7.5pt] print:text-slate-500">
                      Maximum routine branch count
                    </p>
                  </div>
                </div>

                {/* Secondary Architecture Attributes Strip */}
                {isJava && reportData.structural_summary && (
                  <div className="flex flex-wrap items-center gap-x-5 gap-y-1.5 rounded-lg border border-ink-800/80 bg-ink-950/60 px-4 py-2 text-xs text-ink-300 print:border print:border-slate-200 print:bg-slate-50 print:px-3 print:py-1.5 print:text-[8pt] print:text-slate-800">
                    <div>
                      Routines:{' '}
                      <strong className="text-ink-100 print:text-slate-950 font-semibold">
                        {reportData.structural_summary.total_methods || 0}
                      </strong>{' '}
                      (~{reportData.structural_summary.avg_methods_per_class || 0}/class)
                    </div>
                    <span>•</span>
                    <div>
                      Effective SLOC:{' '}
                      <strong className="text-ink-100 print:text-slate-950 font-semibold">
                        {(reportData.structural_summary.total_sloc || 0).toLocaleString()}
                      </strong>
                    </div>
                    <span>•</span>
                    <div>
                      Coupling (CBO Approx):{' '}
                      <strong className="text-ink-100 print:text-slate-950 font-semibold">
                        Avg {reportData.structural_summary.avg_cbo || 0}
                      </strong>{' '}
                      (Peak: {reportData.structural_summary.max_cbo || 0})
                    </div>
                    <span>•</span>
                    <div>
                      Max Inheritance (DIT Local):{' '}
                      <strong className="text-ink-100 print:text-slate-950 font-semibold">
                        {reportData.structural_summary.max_dit || 0}
                      </strong>
                    </div>
                  </div>
                )}
              </div>

              {/* SECTION 4: Defect-Risk Screening Status */}
              <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-5 print:border print:border-slate-300 print:bg-white print:p-3.5 print:break-inside-avoid">
                <div className="flex items-center gap-2">
                  <Shield className="h-4 w-4 text-iris-400 print:text-indigo-900" />
                  <h3 className="text-xs font-bold uppercase tracking-wider text-ink-200 print:text-slate-900">
                    Defect-Risk Screening Status
                  </h3>
                </div>

                <div className="mt-3 rounded-lg border border-ink-800 bg-ink-950/70 p-4 text-xs print:border print:border-slate-200 print:bg-slate-50 print:p-3 print:text-[8.5pt]">
                  <p className="font-semibold text-ink-100 print:text-slate-950">
                    {reportData.defect_screening?.message || 'Structural analysis complete.'}
                  </p>
                  <p className="mt-1 text-ink-400 print:text-slate-700 leading-relaxed">
                    {reportData.defect_screening?.explanation ||
                      'Structural analysis is complete. Some modules may deserve additional review based on their measured complexity.'}
                  </p>

                  {isMlScreened && (
                    <div className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-2 pt-3 border-t border-ink-800/60 print:border-slate-300 print:pt-2">
                      <div className="rounded-lg bg-ink-900/80 p-2.5 border border-ink-800/50 print:border-slate-200 print:bg-white print:p-2">
                        <span className="text-[10px] uppercase font-medium text-ink-400 print:text-[7.5pt] print:text-slate-600">Screened Modules</span>
                        <p className="font-mono font-bold text-base text-ink-100 print:text-sm print:text-slate-950">{reportData.defect_screening.total_screened}</p>
                      </div>
                      <div className="rounded-lg bg-ink-900/80 p-2.5 border border-ink-800/50 print:border-slate-200 print:bg-white print:p-2">
                        <span className="text-[10px] uppercase font-medium text-ink-400 print:text-[7.5pt] print:text-slate-600">High Risk Modules</span>
                        <p className="font-mono font-bold text-base text-danger print:text-sm print:text-rose-700">
                          {reportData.defect_screening.high_risk_count} ({reportData.defect_screening.high_risk_percentage}%)
                        </p>
                      </div>
                      <div className="rounded-lg bg-ink-900/80 p-2.5 border border-ink-800/50 print:border-slate-200 print:bg-white print:p-2">
                        <span className="text-[10px] uppercase font-medium text-ink-400 print:text-[7.5pt] print:text-slate-600">Decision Threshold</span>
                        <p className="font-mono font-bold text-base text-iris-300 print:text-sm print:text-indigo-950">{reportData.defect_screening.threshold}</p>
                      </div>
                      <div className="rounded-lg bg-ink-900/80 p-2.5 border border-ink-800/50 print:border-slate-200 print:bg-white print:p-2">
                        <span className="text-[10px] uppercase font-medium text-ink-400 print:text-[7.5pt] print:text-slate-600">Peak Risk Score</span>
                        <p className="font-mono font-bold text-base text-warn print:text-sm print:text-amber-800">{reportData.defect_screening.max_risk_score}</p>
                      </div>
                    </div>
                  )}

                  <div className="pt-2 print:hidden">
                    <Link
                      to="/analysis"
                      className="inline-flex items-center gap-1.5 text-xs font-semibold text-iris-400 hover:text-iris-300 hover:underline"
                    >
                      <FileSpreadsheet className="h-3.5 w-3.5" />
                      Open CSV Defect Risk Screening Workflow &rarr;
                    </Link>
                  </div>
                </div>
              </div>

              {/* SECTION 5: Priority Findings (Top High-Complexity / Risk Radar) */}
              <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-5 print:border print:border-slate-300 print:bg-white print:p-3.5 print:break-inside-avoid">
                <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h3 className="text-xs font-bold uppercase tracking-wider text-ink-200 print:text-slate-900">
                      Priority Findings: High-Complexity Modules
                    </h3>
                    <p className="mt-0.5 text-xs text-ink-400 print:text-[8pt] print:text-slate-600">
                      Modules exhibiting the highest cyclomatic decision complexity requiring targeted unit tests and code review.
                    </p>
                  </div>
                  {/* Web-only view toggle */}
                  {allModules.length > 10 && (
                    <div className="inline-flex rounded-lg border border-ink-700 bg-ink-950 p-0.5 text-xs print:hidden">
                      <button
                        type="button"
                        onClick={() => setActiveTab('priority')}
                        className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                          activeTab === 'priority'
                            ? 'bg-ink-700 text-ink-50 shadow-sm'
                            : 'text-ink-400 hover:text-ink-100'
                        }`}
                      >
                        Priority Hot-Spots ({highComplexityList.length})
                      </button>
                      <button
                        type="button"
                        onClick={() => setActiveTab('all')}
                        className={`rounded-md px-2.5 py-1 font-medium transition-colors ${
                          activeTab === 'all'
                            ? 'bg-ink-700 text-ink-50 shadow-sm'
                            : 'text-ink-400 hover:text-ink-100'
                        }`}
                      >
                        All Modules ({allModules.length})
                      </button>
                    </div>
                  )}
                </div>

                {/* Search bar when 'all' tab is active on screen */}
                {activeTab === 'all' && (
                  <div className="mt-3 flex items-center gap-2 print:hidden">
                    <div className="relative flex-1 sm:max-w-xs">
                      <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-ink-500" />
                      <input
                        id={searchInputId}
                        type="text"
                        placeholder="Search module path…"
                        value={moduleSearch}
                        onChange={(e) => {
                          setModuleSearch(e.target.value)
                          setPage(1)
                        }}
                        className="w-full rounded-lg border border-ink-700 bg-ink-950 pl-8 pr-3 py-1 text-xs text-ink-100 focus:border-iris-400 focus:outline-none"
                      />
                    </div>
                    <span className="text-xs text-ink-400">
                      Showing {paginatedModules.length} of {filteredModules.length}
                    </span>
                  </div>
                )}

                {/* Priority Table (Displayed in print and when activeTab === 'priority') */}
                {(activeTab === 'priority' || activeTab === 'all') && (
                  <div className="mt-3 overflow-x-auto print:mt-2">
                    <table className="w-full text-left text-xs print:text-[8pt] print:border print:border-slate-300">
                      <thead>
                        <tr className="border-b border-ink-800 bg-ink-850/50 text-ink-400 print:border-b print:border-slate-300 print:bg-slate-100 print:text-slate-900">
                          <th className="px-3 py-2 font-medium">Rank</th>
                          <th className="px-3 py-2 font-medium">Module / Class Identifier</th>
                          <th className="px-3 py-2 font-medium">Type</th>
                          <th className="px-3 py-2 font-medium tabular-nums">LOC</th>
                          <th className="px-3 py-2 font-medium">Metric</th>
                          <th className="px-3 py-2 font-medium text-right tabular-nums">Complexity</th>
                          {isMlScreened && (
                            <th className="px-3 py-2 font-medium text-right tabular-nums">Risk Score</th>
                          )}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-ink-800/60 font-mono print:divide-slate-200">
                        {(activeTab === 'priority' ? highComplexityList : paginatedModules).map((m, idx) => (
                          <tr
                            key={m.id || idx}
                            className="transition-colors hover:bg-ink-850/40 print:hover:bg-transparent print:odd:bg-white print:even:bg-slate-50"
                          >
                            <td className="px-3 py-2 text-ink-500 print:text-slate-600">
                              #{idx + 1 + (activeTab === 'all' ? (page - 1) * pageSize : 0)}
                            </td>
                            <td className="px-3 py-2 font-medium text-ink-100 print:text-slate-950 max-w-sm truncate" title={m.module_path}>
                              {m.module_path}
                            </td>
                            <td className="px-3 py-2 text-ink-400 print:text-slate-700 capitalize font-sans">
                              {m.module_type || 'class'}
                            </td>
                            <td className="px-3 py-2 tabular-nums text-ink-300 print:text-slate-800">
                              {m.loc}
                            </td>
                            <td className="px-3 py-2 text-ink-400 print:text-slate-700 font-sans">
                              {m.complexity_metric}
                            </td>
                            <td className="px-3 py-2 text-right font-bold text-iris-300 print:text-indigo-950 tabular-nums">
                              {m.complexity_value}
                            </td>
                            {isMlScreened && (
                              <td className="px-3 py-2 text-right tabular-nums">
                                <span
                                  className={`font-semibold ${
                                    m.risk_class === 'high_risk'
                                      ? 'text-danger print:text-rose-700'
                                      : 'text-emerald-400 print:text-emerald-700'
                                  }`}
                                >
                                  {m.risk_score !== undefined ? m.risk_score.toFixed(4) : '—'}
                                </span>
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>
                    </table>

                    {/* Pagination in web view if 'all' tab */}
                    {activeTab === 'all' && totalPages > 1 && (
                      <div className="mt-3 flex items-center justify-between text-xs text-ink-400 print:hidden">
                        <span>Page {page} of {totalPages}</span>
                        <div className="flex items-center gap-1.5">
                          <button
                            type="button"
                            disabled={page <= 1}
                            onClick={() => setPage((p) => Math.max(1, p - 1))}
                            className="rounded border border-ink-700 bg-ink-850 px-2 py-0.5 disabled:opacity-40"
                          >
                            Prev
                          </button>
                          <button
                            type="button"
                            disabled={page >= totalPages}
                            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                            className="rounded border border-ink-700 bg-ink-850 px-2 py-0.5 disabled:opacity-40"
                          >
                            Next
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>

              {/* SECTION 6: Recommended Next Steps */}
              <div className="rounded-xl border border-ink-800 bg-ink-900/60 p-5 print:border print:border-slate-300 print:bg-white print:p-3.5 print:break-inside-avoid">
                <h3 className="text-xs font-bold uppercase tracking-wider text-ink-200 print:text-slate-900 mb-2.5">
                  Actionable Engineering Next Steps
                </h3>
                <div className="space-y-2 text-xs text-ink-200 print:text-[8.5pt] print:text-slate-800">
                  {reportData.recommendations && reportData.recommendations.length > 0 ? (
                    reportData.recommendations.map((rec, i) => (
                      <div
                        key={i}
                        className="flex items-start gap-2.5 rounded-lg border border-ink-800/80 bg-ink-950/40 p-2.5 print:border print:border-slate-200 print:bg-slate-50 print:p-2"
                      >
                        <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-iris-500/20 text-[10px] font-bold text-iris-300 print:border print:border-indigo-900 print:text-indigo-950">
                          {i + 1}
                        </span>
                        <p className="leading-relaxed">{rec}</p>
                      </div>
                    ))
                  ) : (
                    <p className="text-ink-400 print:text-slate-600">Maintain current modular architecture and unit test coverage.</p>
                  )}
                </div>
              </div>

              {/* SECTION 7: Assessment Methodology & Scientific Limitations */}
              <div className="rounded-xl border border-ink-800 bg-ink-950/70 p-5 print:border-t print:border-slate-300 print:bg-transparent print:p-2 print:break-inside-avoid">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-ink-300 print:text-[8pt] print:text-slate-700">
                    <ShieldAlert className="h-4 w-4 text-iris-400 print:text-slate-600" />
                    Assessment Methodology & Scientific Limitations
                  </div>
                  <button
                    type="button"
                    onClick={() => setShowGlossary(!showGlossary)}
                    className="flex items-center gap-1 text-xs text-iris-400 hover:text-iris-300 print:hidden"
                  >
                    <span>{showGlossary ? 'Hide Definitions' : 'View Metric Definitions'}</span>
                    {showGlossary ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                  </button>
                </div>

                <div className="mt-3 grid gap-3 sm:grid-cols-3 text-xs leading-relaxed text-ink-400 print:mt-1.5 print:grid-cols-3 print:gap-2 print:text-[7.5pt] print:text-slate-600">
                  <div className="space-y-0.5">
                    <p className="font-semibold text-ink-200 print:text-slate-800">Static AST Extraction</p>
                    <p>{reportData.scientific_limitations?.ast_tooling_disclaimer}</p>
                  </div>
                  <div className="space-y-0.5">
                    <p className="font-semibold text-ink-200 print:text-slate-800">Decoupled ML Screening</p>
                    <p>{reportData.scientific_limitations?.model_decoupling_notice}</p>
                  </div>
                  <div className="space-y-0.5">
                    <p className="font-semibold text-ink-200 print:text-slate-800">Complexity Interpretation</p>
                    <p>{reportData.scientific_limitations?.complexity_interpretation}</p>
                  </div>
                </div>

                {/* Metric Definitions Reference (Expandable in UI) */}
                {reportData.metric_definitions && Object.keys(reportData.metric_definitions).length > 0 && showGlossary && (
                  <div className="mt-4 border-t border-ink-800/80 pt-4 print:hidden">
                    <h4 className="text-xs font-semibold text-ink-300 mb-2.5">
                      Extracted Metric Definitions Reference
                    </h4>
                    <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
                      {Object.entries(reportData.metric_definitions).map(([name, desc]) => (
                        <div key={name} className="rounded-lg border border-ink-800 bg-ink-950/40 p-2.5">
                          <span className="font-mono font-semibold text-iris-300">{name}</span>
                          <p className="mt-0.5 text-ink-400">{desc}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  )
}
