import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  Archive,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  CircleAlert,
  Code2,
  Download,
  FileText,
  FolderArchive,
  GitBranch,
  Info,
  Layers,
  LoaderCircle,
  Lock,
  Play,
  RotateCcw,
  Search,
  Shield,
  Trash2,
  Upload,
  X,
} from 'lucide-react'
import {
  deleteProject,
  getProjectReport,
  importGithubProject,
  listProjects,
  scanProject,
  uploadProject,
} from '../api/projects'
import Button from '../components/ui/Button'
import Card from '../components/ui/Card'
import EmptyState from '../components/ui/EmptyState'
import PageHeader from '../components/ui/PageHeader'
import { exportMetricsToCsv, downloadProjectMetricsFromBackend } from '../lib/exportMetrics'

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${(bytes / Math.pow(k, i)).toFixed(1)} ${sizes[i]}`
}

function LanguageBadge({ language }) {
  const lang = (language || '').toLowerCase()
  if (lang === 'java') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-iris-400/30 bg-iris-400/10 px-2.5 py-0.5 text-xs font-medium text-iris-300">
        <Code2 className="h-3 w-3" aria-hidden="true" />
        Java
      </span>
    )
  }
  if (lang === 'python') {
    return (
      <span className="inline-flex items-center gap-1.5 rounded-full border border-warn/30 bg-warn/10 px-2.5 py-0.5 text-xs font-medium text-warn">
        <Code2 className="h-3 w-3" aria-hidden="true" />
        Python
      </span>
    )
  }
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border border-ink-700 bg-ink-850 px-2.5 py-0.5 text-xs font-medium text-ink-400">
      Other
    </span>
  )
}

function GitHubIcon({ className = 'h-4 w-4' }) {
  return (
    <svg className={className} fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fillRule="evenodd"
        clipRule="evenodd"
        d="M12 2C6.477 2 2 6.484 2 12.017c0 4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-.608.069-.608 1.003.07 1.53 1.032 1.53 1.032.892 1.53 2.341 1.088 2.91.832.092-.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 0 0022 12.017C22 6.484 17.522 2 12 2z"
      />
    </svg>
  )
}

export default function ProjectInput() {
  const [projects, setProjects] = useState([])
  const [isLoadingProjects, setIsLoadingProjects] = useState(true)
  const [searchQuery, setSearchQuery] = useState('')

  // Tab mode: 'zip' | 'github'
  const [importMode, setImportMode] = useState('zip')

  // ZIP Upload form
  const [projectName, setProjectName] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [isDragOver, setIsDragOver] = useState(false)
  const fileInputRef = useRef(null)

  // GitHub Import form
  const [githubUrl, setGithubUrl] = useState('')
  const [githubBranch, setGithubBranch] = useState('')
  const [githubName, setGithubName] = useState('')

  // Pipeline lifecycle state
  const [uploadPhase, setUploadPhase] = useState('idle') // idle | processing | success | error
  const [processingStatus, setProcessingStatus] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [recentUpload, setRecentUpload] = useState(null)
  const [isExportingMetrics, setIsExportingMetrics] = useState(false)

  // Modal states
  const [detailsProject, setDetailsProject] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [isDeleting, setIsDeleting] = useState(false)
  const [scanningProjectId, setScanningProjectId] = useState(null)
  const [scanNotification, setScanNotification] = useState(null)

  async function refreshProjects() {
    setIsLoadingProjects(true)
    try {
      const data = await listProjects()
      setProjects(Array.isArray(data) ? data : [])
    } catch {
      // Non-blocking
    } finally {
      setIsLoadingProjects(false)
    }
  }

  useEffect(() => {
    let ignore = false
    listProjects()
      .then((data) => {
        if (!ignore) {
          setProjects(Array.isArray(data) ? data : [])
          setIsLoadingProjects(false)
        }
      })
      .catch(() => {
        if (!ignore) {
          setIsLoadingProjects(false)
        }
      })
    return () => {
      ignore = true
    }
  }, [])

  function handleFileChange(event) {
    const file = event.target.files?.[0]
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.zip')) {
      setErrorMessage('Please select a valid .zip project archive.')
      setUploadPhase('error')
      return
    }
    setSelectedFile(file)
    setErrorMessage('')
    setUploadPhase('idle')
  }

  function handleDrop(event) {
    event.preventDefault()
    setIsDragOver(false)
    const file = event.dataTransfer.files?.[0]
    if (!file) return
    if (!file.name.toLowerCase().endsWith('.zip')) {
      setErrorMessage('Please drop a valid .zip project archive.')
      setUploadPhase('error')
      return
    }
    setSelectedFile(file)
    setErrorMessage('')
    setUploadPhase('idle')
  }

  async function handleZipUpload(event) {
    event.preventDefault()
    if (!selectedFile) {
      setErrorMessage('Please choose a ZIP archive to upload.')
      setUploadPhase('error')
      return
    }

    setUploadPhase('processing')
    setProcessingStatus('Unpacking archive and validating sandboxed security…')
    setErrorMessage('')

    const formData = new FormData()
    formData.append('file', selectedFile)
    if (projectName.trim()) {
      formData.append('name', projectName.trim())
    }

    try {
      const created = await uploadProject(formData)
      setRecentUpload(created)
      setUploadPhase('success')
      setSelectedFile(null)
      setProjectName('')
      if (fileInputRef.current) fileInputRef.current.value = ''
      refreshProjects()
    } catch (err) {
      setErrorMessage(err.message || 'Failed to upload and extract project archive.')
      setUploadPhase('error')
    }
  }

  async function handleGithubImport(event) {
    event.preventDefault()
    const trimmedUrl = githubUrl.trim()
    if (!trimmedUrl) {
      setErrorMessage('Please provide a valid public GitHub repository URL.')
      setUploadPhase('error')
      return
    }

    if (!trimmedUrl.toLowerCase().startsWith('https://github.com/')) {
      setErrorMessage("Please enter a supported GitHub repository URL starting with 'https://github.com/owner/repository'.")
      setUploadPhase('error')
      return
    }

    setUploadPhase('processing')
    setProcessingStatus('Contacting GitHub, downloading repository archive, and scanning codebase…')
    setErrorMessage('')

    try {
      const created = await importGithubProject({
        url: trimmedUrl,
        branch: githubBranch.trim() || undefined,
        name: githubName.trim() || undefined,
      })
      setRecentUpload(created)
      setUploadPhase('success')
      setGithubUrl('')
      setGithubBranch('')
      setGithubName('')
      refreshProjects()
    } catch (err) {
      setErrorMessage(err.message || 'Failed to import repository from GitHub.')
      setUploadPhase('error')
    }
  }

  async function handleDownloadMetrics(projectToExport) {
    if (!projectToExport) return
    setIsExportingMetrics(true)
    try {
      await downloadProjectMetricsFromBackend(projectToExport.id, projectToExport.name)
    } catch {
      try {
        const report = await getProjectReport(projectToExport.id)
        exportMetricsToCsv(report, projectToExport.name)
      } catch (err) {
        alert(`Export failed: ${err.message || 'No metrics found'}`)
      }
    } finally {
      setIsExportingMetrics(false)
    }
  }

  async function handleDeleteConfirm() {
    if (!deleteTarget) return
    setIsDeleting(true)
    try {
      await deleteProject(deleteTarget.id)
      if (recentUpload?.id === deleteTarget.id) {
        setRecentUpload(null)
        setUploadPhase('idle')
      }
      setDeleteTarget(null)
      refreshProjects()
    } catch (err) {
      alert(`Deletion failed: ${err.message || 'Unknown error'}`)
    } finally {
      setIsDeleting(false)
    }
  }

  async function handleScanProject(projId) {
    setScanningProjectId(projId)
    setScanNotification(null)
    try {
      const res = await scanProject(projId)
      setScanNotification({
        type: 'success',
        text: `Scan finished for project #${projId}! Extracted ${res.scanned_modules_count} modules with ${res.total_metrics_count} metrics.`,
      })
      await refreshProjects()
    } catch (err) {
      setScanNotification({
        type: 'error',
        text: `Scan failed: ${err.message || 'Unknown error'}`,
      })
    } finally {
      setScanningProjectId(null)
    }
  }

  const filteredProjects = useMemo(() => {
    if (!searchQuery.trim()) return projects
    const q = searchQuery.toLowerCase().trim()
    return projects.filter(
      (p) =>
        (p.name || '').toLowerCase().includes(q) ||
        (p.primary_language || '').toLowerCase().includes(q) ||
        (p.source_reference || '').toLowerCase().includes(q)
    )
  }, [projects, searchQuery])

  return (
    <div className="space-y-6">
      <PageHeader
        title="Project Intake & Codebase Import"
        description="Safely import software repositories via public GitHub URL or local ZIP archive, extract structural code metrics, and prepare project models for architectural analysis."
        actions={
          <Button variant="secondary" icon={RotateCcw} onClick={refreshProjects} loading={isLoadingProjects}>
            Refresh Projects
          </Button>
        }
      />

      {/* Error notification */}
      {uploadPhase === 'error' && (
        <div
          className="flex items-start justify-between gap-3 rounded-xl border border-danger/40 bg-danger/10 p-4 text-sm"
          role="alert"
        >
          <div className="flex items-start gap-3">
            <CircleAlert className="mt-0.5 h-5 w-5 shrink-0 text-danger" aria-hidden="true" />
            <div>
              <p className="font-semibold text-danger">Import or Extraction Failed</p>
              <p className="mt-1 text-ink-200">{errorMessage}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setUploadPhase('idle')}
            className="text-ink-400 hover:text-ink-100"
            aria-label="Dismiss error"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Post-Scan Completion & Analysis Workflow Card */}
      {recentUpload && uploadPhase === 'success' && (
        <div
          className="rounded-2xl border border-iris-500/40 bg-gradient-to-br from-ink-900 to-ink-950 p-6 shadow-lg shadow-iris-500/5 ring-1 ring-iris-500/20"
          role="region"
          aria-label="Analysis Completion Workflow"
        >
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
            <div className="space-y-3">
              <div className="flex flex-wrap items-center gap-2">
                {recentUpload.latest_run?.status === 'completed' ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-xs font-semibold text-emerald-300">
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    Codebase Analyzed Successfully
                  </span>
                ) : recentUpload.latest_run?.status === 'failed' ? (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-danger/30 bg-danger/10 px-2.5 py-0.5 text-xs font-semibold text-danger">
                    <CircleAlert className="h-3.5 w-3.5" />
                    Codebase Scan Failed
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-ink-700 bg-ink-850 px-2.5 py-0.5 text-xs font-semibold text-ink-300">
                    <FolderArchive className="h-3.5 w-3.5" />
                    Repository Imported (No Supported Source Files)
                  </span>
                )}
                <span className="text-xs text-ink-500">•</span>
                <span className="font-mono text-xs text-ink-400">ID #{recentUpload.id}</span>
              </div>

              <div>
                <h3 className="text-xl font-bold tracking-tight text-ink-50">
                  {recentUpload.name}
                </h3>
                <p className="mt-1 text-xs text-ink-400">
                  Source Snapshot:{' '}
                  <span className="font-mono text-ink-200">
                    {recentUpload.source_reference || 'Uploaded ZIP Archive'}
                  </span>
                </p>
              </div>

              {/* Summary KPIs */}
              <div className="flex flex-wrap items-center gap-4 text-xs text-ink-300">
                <div className="flex items-center gap-1.5">
                  <span className="text-ink-400">Language:</span>
                  <LanguageBadge language={recentUpload.primary_language} />
                </div>
                <span>•</span>
                <div>
                  Modules Analyzed:{' '}
                  <strong className="text-ink-100">
                    {recentUpload.latest_run?.modules_count ?? recentUpload.stats?.source_files ?? 0}
                  </strong>
                </div>
                <span>•</span>
                <div>
                  Source Files:{' '}
                  <strong className="text-ink-100">{recentUpload.stats?.source_files ?? 0}</strong>
                </div>
                <span>•</span>
                <div>
                  Extracted Size:{' '}
                  <strong className="text-ink-100">
                    {formatBytes(recentUpload.stats?.total_size_bytes)}
                  </strong>
                </div>
              </div>


            </div>

            <button
              type="button"
              onClick={() => setUploadPhase('idle')}
              className="self-start rounded-lg p-1.5 text-ink-400 hover:bg-ink-800 hover:text-ink-100"
              aria-label="Dismiss completion card"
            >
              <X className="h-5 w-5" />
            </button>
          </div>

          {/* 4 Clear Post-Scan Actions */}
          <div className="mt-6 border-t border-ink-800/80 pt-5">
            <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-ink-400">
              Next Actions for This Project
            </p>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {/* Action 1: View Project Analysis */}
              <Link
                to={`/projects/${recentUpload.id}/metrics`}
                className="group flex flex-col justify-between rounded-xl border border-iris-500/30 bg-iris-500/10 p-4 transition-all hover:border-iris-400 hover:bg-iris-500/20"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <BarChart3 className="h-5 w-5 text-iris-300" />
                    <ArrowRight className="h-4 w-4 text-iris-400 transition-transform group-hover:translate-x-1" />
                  </div>
                  <h4 className="mt-3 text-sm font-semibold text-ink-50">1. View Project Analysis</h4>
                  <p className="mt-1 text-xs text-ink-300">
                    Inspect module metrics, McCabe complexity hot-spots, and coupling indicators in the Metrics Explorer.
                  </p>
                </div>
                <span className="mt-3 text-[11px] font-semibold text-iris-300">Open Explorer &rarr;</span>
              </Link>

              {/* Action 2: Download Extracted Metrics */}
              <button
                type="button"
                onClick={() => handleDownloadMetrics(recentUpload)}
                disabled={isExportingMetrics}
                className="group flex flex-col justify-between rounded-xl border border-ink-700 bg-ink-850 p-4 text-left transition-all hover:border-iris-500/40 hover:bg-ink-800 disabled:opacity-50"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <Download className="h-5 w-5 text-ink-200" />
                    {isExportingMetrics && <LoaderCircle className="h-4 w-4 animate-spin text-iris-300" />}
                  </div>
                  <h4 className="mt-3 text-sm font-semibold text-ink-50">2. Download Extracted Metrics</h4>
                  <p className="mt-1 text-xs text-ink-300">
                    Export all extracted module metrics as a standard RFC-4180 CSV file with safe filename.
                  </p>
                </div>
                <span className="mt-3 text-[11px] font-semibold text-iris-300">
                  {isExportingMetrics ? 'Exporting CSV…' : 'Download Metrics CSV &darr;'}
                </span>
              </button>

              {/* Action 3: Generate Report */}
              <Link
                to={`/reports?project=${recentUpload.id}`}
                className="group flex flex-col justify-between rounded-xl border border-ink-700 bg-ink-850 p-4 transition-all hover:border-iris-500/40 hover:bg-ink-800"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <FileText className="h-5 w-5 text-ink-200" />
                    <ArrowRight className="h-4 w-4 text-ink-400 transition-transform group-hover:translate-x-1" />
                  </div>
                  <h4 className="mt-3 text-sm font-semibold text-ink-50">3. Generate Report</h4>
                  <p className="mt-1 text-xs text-ink-300">
                    Review the executive summary, complexity KPIs, radar findings, and print/export to PDF.
                  </p>
                </div>
                <span className="mt-3 text-[11px] font-semibold text-iris-300">Open Audit Report &rarr;</span>
              </Link>

              {/* Action 4: Screen Defect Risk (Compatibility restricted) */}
              <div className="flex flex-col justify-between rounded-xl border border-ink-800 bg-ink-950/60 p-4 opacity-90">
                <div>
                  <div className="flex items-center justify-between">
                    <Layers className="h-5 w-5 text-ink-500" />
                    <span className="rounded-full bg-ink-800 px-2 py-0.5 text-[10px] font-semibold text-amber-400/90 border border-amber-500/30">
                      Screening Unavailable
                    </span>
                  </div>
                  <h4 className="mt-3 text-sm font-semibold text-ink-300">4. Screen Defect Risk</h4>
                  <p className="mt-1 text-xs text-ink-400">
                    Defect-risk screening is unavailable because raw AST metrics have not been validated against the CatBoost model. Use the compatible CSV workflow instead.
                  </p>
                </div>
                <Link
                  to="/analysis"
                  className="mt-3 text-[11px] font-semibold text-iris-400 hover:text-iris-300 hover:underline"
                >
                  Run Compatible CSV Screening &rarr;
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Main Import Interface & Guidelines */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Intake Card with Tabs */}
        <div className="lg:col-span-2">
          <Card
            title="Import Software Project"
            description="Choose an import method to unpack source code for architectural metric extraction."
          >
            {/* Tab Selector */}
            <div className="mb-5 flex rounded-lg border border-ink-800 bg-ink-950 p-1">
              <button
                type="button"
                onClick={() => {
                  setImportMode('zip')
                  setErrorMessage('')
                }}
                className={`flex flex-1 items-center justify-center gap-2 rounded-md py-2 text-xs font-semibold transition-colors ${
                  importMode === 'zip'
                    ? 'bg-iris-500 text-white shadow-sm'
                    : 'text-ink-400 hover:text-ink-200'
                }`}
              >
                <Archive className="h-3.5 w-3.5" />
                Upload ZIP Archive
              </button>
              <button
                type="button"
                onClick={() => {
                  setImportMode('github')
                  setErrorMessage('')
                }}
                className={`flex flex-1 items-center justify-center gap-2 rounded-md py-2 text-xs font-semibold transition-colors ${
                  importMode === 'github'
                    ? 'bg-iris-500 text-white shadow-sm'
                    : 'text-ink-400 hover:text-ink-200'
                }`}
              >
                <GitHubIcon className="h-3.5 w-3.5" />
                Import from GitHub
              </button>
            </div>

            {/* TAB 1: ZIP Upload */}
            {importMode === 'zip' && (
              <form onSubmit={handleZipUpload} className="space-y-4">
                <div>
                  <label htmlFor="project-name-input" className="mb-1 block text-xs font-medium text-ink-300">
                    Project Name <span className="text-ink-500">(Optional — defaults to archive name)</span>
                  </label>
                  <input
                    id="project-name-input"
                    type="text"
                    placeholder="e.g. MySoftwareProject"
                    value={projectName}
                    onChange={(e) => setProjectName(e.target.value)}
                    disabled={uploadPhase === 'processing'}
                    className="w-full rounded-lg border border-ink-700 bg-ink-850 px-3 py-2 text-sm text-ink-100 placeholder:text-ink-500 focus:border-iris-400 focus:outline-none"
                  />
                </div>

                {/* Drag and Drop Area */}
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
                    accept=".zip"
                    onChange={handleFileChange}
                    className="hidden"
                    id="project-zip-input"
                  />

                  {uploadPhase === 'processing' ? (
                    <div className="flex flex-col items-center py-6">
                      <LoaderCircle className="h-10 w-10 animate-spin text-iris-300" />
                      <p className="mt-4 text-sm font-medium text-ink-100">{processingStatus}</p>
                      <p className="mt-1 text-xs text-ink-400">
                        Sandboxed verification, Zip Slip defense, and AST language inspection in progress.
                      </p>
                    </div>
                  ) : (
                    <>
                      <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-ink-800 text-iris-300 ring-1 ring-ink-700">
                        <FolderArchive className="h-6 w-6" aria-hidden="true" />
                      </div>
                      <h3 className="mt-4 text-sm font-semibold text-ink-50">
                        {selectedFile ? selectedFile.name : 'Choose or drop a project ZIP archive'}
                      </h3>
                      <p className="mt-1 text-xs text-ink-400">
                        {selectedFile
                          ? `Size: ${formatBytes(selectedFile.size)} • Click browse to replace`
                          : 'Standard ZIP archive up to 50MB (max 100MB uncompressed).'}
                      </p>

                      <div className="mt-5 flex flex-wrap items-center justify-center gap-3">
                        <Button
                          type="button"
                          variant="secondary"
                          icon={Archive}
                          onClick={() => fileInputRef.current?.click()}
                        >
                          {selectedFile ? 'Change File' : 'Browse ZIP File'}
                        </Button>
                        {selectedFile && (
                          <Button
                            type="submit"
                            variant="primary"
                            icon={Upload}
                            loading={uploadPhase === 'processing'}
                          >
                            Upload & Analyze
                          </Button>
                        )}
                      </div>
                    </>
                  )}
                </div>
              </form>
            )}

            {/* TAB 2: GitHub Import */}
            {importMode === 'github' && (
              <form onSubmit={handleGithubImport} className="space-y-4">
                <div>
                  <label htmlFor="github-url-input" className="mb-1 block text-xs font-medium text-ink-300">
                    GitHub Repository URL <span className="text-danger">*</span>
                  </label>
                  <div className="relative">
                    <input
                      id="github-url-input"
                      type="url"
                      required
                      placeholder="https://github.com/owner/repository"
                      value={githubUrl}
                      onChange={(e) => setGithubUrl(e.target.value)}
                      disabled={uploadPhase === 'processing'}
                      className="w-full rounded-lg border border-ink-700 bg-ink-850 py-2 pl-9 pr-3 text-sm text-ink-100 placeholder:text-ink-500 focus:border-iris-400 focus:outline-none"
                    />
                    <GitHubIcon className="absolute left-3 top-2.5 h-4 w-4 text-ink-400" />
                  </div>
                  <p className="mt-1 text-xs text-ink-500">
                    Supports public repositories, e.g. <code className="text-ink-400">https://github.com/pallets/flask</code>
                  </p>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label htmlFor="github-branch-input" className="mb-1 block text-xs font-medium text-ink-300">
                      Branch / Tag <span className="text-ink-500">(Optional — defaults to default branch)</span>
                    </label>
                    <div className="relative">
                      <input
                        id="github-branch-input"
                        type="text"
                        placeholder="e.g. main, master, or v1.0"
                        value={githubBranch}
                        onChange={(e) => setGithubBranch(e.target.value)}
                        disabled={uploadPhase === 'processing'}
                        className="w-full rounded-lg border border-ink-700 bg-ink-850 py-2 pl-9 pr-3 text-sm text-ink-100 placeholder:text-ink-500 focus:border-iris-400 focus:outline-none"
                      />
                      <GitBranch className="absolute left-3 top-2.5 h-4 w-4 text-ink-400" />
                    </div>
                  </div>

                  <div>
                    <label htmlFor="github-name-input" className="mb-1 block text-xs font-medium text-ink-300">
                      Project Display Name <span className="text-ink-500">(Optional)</span>
                    </label>
                    <input
                      id="github-name-input"
                      type="text"
                      placeholder="e.g. Flask Core"
                      value={githubName}
                      onChange={(e) => setGithubName(e.target.value)}
                      disabled={uploadPhase === 'processing'}
                      className="w-full rounded-lg border border-ink-700 bg-ink-850 px-3 py-2 text-sm text-ink-100 placeholder:text-ink-500 focus:border-iris-400 focus:outline-none"
                    />
                  </div>
                </div>

                {uploadPhase === 'processing' ? (
                  <div className="flex flex-col items-center rounded-xl border border-ink-700 bg-ink-850/60 p-6 text-center">
                    <LoaderCircle className="h-8 w-8 animate-spin text-iris-300" />
                    <p className="mt-3 text-sm font-semibold text-ink-100">{processingStatus}</p>
                    <p className="mt-1 text-xs text-ink-400">
                      Enforcing SSRF boundaries, streaming download limits (50MB), and AST metric extraction.
                    </p>
                  </div>
                ) : (
                  <div className="pt-2">
                    <Button
                      type="submit"
                      variant="primary"
                      icon={Download}
                      disabled={!githubUrl.trim()}
                    >
                      Import & Analyze Codebase
                    </Button>
                  </div>
                )}
              </form>
            )}
          </Card>
        </div>

        {/* Security and Policies Card */}
        <div className="space-y-6">
          <Card title="Security & Safety Controls">
            <div className="space-y-3.5 text-xs leading-relaxed text-ink-300">
              <div className="flex gap-2.5 rounded-lg border border-ink-800 bg-ink-850 p-3">
                <Shield className="mt-0.5 h-4 w-4 shrink-0 text-iris-300" aria-hidden="true" />
                <div>
                  <p className="font-semibold text-ink-100">SSRF & Sandboxed Extraction</p>
                  <p className="mt-0.5 text-ink-400">
                    GitHub imports restrict downloads to verified GitHub domains only. Zip Slip path traversal and archive expansion bombs are strictly defended.
                  </p>
                </div>
              </div>

              <div className="flex gap-2.5 rounded-lg border border-ink-800 bg-ink-850 p-3">
                <Lock className="mt-0.5 h-4 w-4 shrink-0 text-iris-300" aria-hidden="true" />
                <div>
                  <p className="font-semibold text-ink-100">Zero Code Execution</p>
                  <p className="mt-0.5 text-ink-400">
                    Source files are inspected via static AST parsing only. No build scripts, setup scripts, or binaries are executed.
                  </p>
                </div>
              </div>

              <div className="rounded-lg border border-ink-800 bg-ink-850 p-3">
                <p className="font-semibold text-ink-100">Automatic Artifact Exclusion</p>
                <p className="mt-1 text-ink-400">
                  Skipped during extraction: <code className="text-ink-300">.git</code>, <code className="text-ink-300">node_modules</code>, <code className="text-ink-300">.venv</code>, <code className="text-ink-300">__pycache__</code>.
                </p>
              </div>
            </div>
          </Card>
        </div>
      </div>

      {/* Managed Projects List */}
      <Card
        title="Managed Software Projects"
        description="Software codebases registered in your workspace. Select a project to inspect its AST metrics or generate an audit report."
      >
        {/* Table Search & Filter */}
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative w-full max-w-sm">
            <input
              type="text"
              placeholder="Search projects by name, language, or repository..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded-lg border border-ink-700 bg-ink-850 py-1.5 pl-8 pr-3 text-xs text-ink-100 placeholder:text-ink-500 focus:border-iris-400 focus:outline-none"
            />
            <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-ink-400" />
          </div>

          <div className="text-xs text-ink-400">
            Showing <strong className="text-ink-100">{filteredProjects.length}</strong> of{' '}
            <strong className="text-ink-100">{projects.length}</strong> projects
          </div>
        </div>

        {scanNotification && (
          <div
            role="status"
            className={`mb-4 flex items-start gap-3 rounded-xl border p-3.5 text-xs ${
              scanNotification.type === 'success'
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                : 'border-danger/30 bg-danger/10 text-danger'
            }`}
          >
            {scanNotification.type === 'success' ? (
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
            ) : (
              <CircleAlert className="mt-0.5 h-4 w-4 shrink-0 text-danger" />
            )}
            <div className="flex-1 font-medium leading-relaxed">{scanNotification.text}</div>
            <button
              type="button"
              onClick={() => setScanNotification(null)}
              className="text-ink-400 hover:text-ink-200"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}

        {isLoadingProjects ? (
          <div className="flex flex-col items-center py-10" aria-busy="true">
            <LoaderCircle className="h-6 w-6 animate-spin text-iris-300" />
            <p className="mt-2 text-xs text-ink-400">Loading project repository…</p>
          </div>
        ) : filteredProjects.length === 0 ? (
          <EmptyState
            icon={FolderArchive}
            title={projects.length === 0 ? 'No projects uploaded yet' : 'No matching projects found'}
            description={
              projects.length === 0
                ? 'Import a public GitHub repository or upload a ZIP archive above to begin source metrics analysis.'
                : 'Try adjusting your search query to find registered projects.'
            }
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-ink-800 bg-ink-850/50 text-ink-400">
                  <th scope="col" className="px-4 py-3 font-medium">Project</th>
                  <th scope="col" className="px-4 py-3 font-medium">Source</th>
                  <th scope="col" className="px-4 py-3 font-medium">Language</th>
                  <th scope="col" className="px-4 py-3 font-medium tabular-nums">Source Files</th>
                  <th scope="col" className="px-4 py-3 font-medium">Status</th>
                  <th scope="col" className="px-4 py-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-ink-800/60">
                {filteredProjects.map((proj) => (
                  <tr key={proj.id} className="transition-colors hover:bg-ink-850/40">
                    <td className="px-4 py-3">
                      <div className="font-medium text-ink-100">{proj.name}</div>
                      <div className="font-mono text-[11px] text-ink-500">ID #{proj.id}</div>
                    </td>
                    <td className="px-4 py-3">
                      {proj.source_type === 'github' ? (
                        <div className="flex items-center gap-1.5 text-ink-300 font-mono text-[11px]">
                          <GitHubIcon className="h-3.5 w-3.5 shrink-0 text-ink-400" />
                          <span className="truncate max-w-[200px]" title={proj.source_reference}>
                            {proj.source_reference?.replace('https://github.com/', '') || 'GitHub'}
                          </span>
                        </div>
                      ) : (
                        <div className="flex items-center gap-1.5 text-ink-400 text-[11px]">
                          <Archive className="h-3.5 w-3.5 shrink-0" />
                          <span>ZIP Archive</span>
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <LanguageBadge language={proj.primary_language} />
                    </td>
                    <td className="px-4 py-3 tabular-nums text-ink-200">
                      {proj.stats?.source_files ?? 0}
                    </td>
                    <td className="px-4 py-3">
                      {proj.latest_run?.status === 'completed' ? (
                        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-medium text-emerald-300">
                          <CheckCircle2 className="h-3 w-3" />
                          Scanned ({proj.latest_run.modules_count ?? 0} modules)
                        </span>
                      ) : proj.latest_run?.status === 'running' || scanningProjectId === proj.id ? (
                        <span className="inline-flex items-center gap-1.5 rounded-full border border-iris-400/30 bg-iris-400/10 px-2.5 py-0.5 text-[11px] font-medium text-iris-300">
                          <LoaderCircle className="h-3 w-3 animate-spin" />
                          Scanning…
                        </span>
                      ) : proj.latest_run?.status === 'failed' ? (
                        <span className="inline-flex items-center gap-1.5 rounded-full border border-danger/30 bg-danger/10 px-2.5 py-0.5 text-[11px] font-medium text-danger">
                          <CircleAlert className="h-3 w-3" />
                          Scan Failed
                        </span>
                      ) : proj.latest_run?.status === 'unsupported' || (!proj.primary_language || (proj.primary_language !== 'java' && proj.primary_language !== 'python')) ? (
                        <span className="inline-flex rounded-full border border-ink-700 bg-ink-850 px-2.5 py-0.5 text-[11px] text-ink-400">
                          Unsupported
                        </span>
                      ) : (
                        <span className="inline-flex rounded-full border border-ink-700 bg-ink-850 px-2.5 py-0.5 text-[11px] text-ink-300">
                          Ready to Scan
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-2">
                        {proj.latest_run?.status === 'completed' && (
                          <>
                            <Link
                              to={`/projects/${proj.id}/metrics`}
                              className="inline-flex items-center gap-1 rounded bg-iris-400/15 px-2.5 py-1 text-xs font-semibold text-iris-300 hover:bg-iris-400/25 hover:text-iris-200 transition-colors"
                            >
                              <BarChart3 className="h-3.5 w-3.5" />
                              Metrics
                            </Link>
                            <Link
                              to={`/reports?project=${proj.id}`}
                              className="inline-flex items-center gap-1 rounded border border-ink-700 bg-ink-850 px-2.5 py-1 text-xs font-semibold text-ink-300 hover:border-iris-400/40 hover:text-iris-300 transition-colors"
                            >
                              <FileText className="h-3.5 w-3.5" />
                              Report
                            </Link>
                            <button
                              type="button"
                              onClick={() => handleDownloadMetrics(proj)}
                              disabled={isExportingMetrics}
                              title="Export Metrics CSV"
                              className="inline-flex items-center gap-1 rounded border border-ink-700 bg-ink-850 px-2.5 py-1 text-xs font-semibold text-ink-300 hover:border-iris-400/40 hover:text-iris-300 transition-colors disabled:opacity-40"
                            >
                              <Download className="h-3.5 w-3.5" />
                              Export CSV
                            </button>
                          </>
                        )}
                        {(proj.primary_language === 'java' || proj.primary_language === 'python') && (
                          <button
                            type="button"
                            disabled={scanningProjectId === proj.id}
                            onClick={() => handleScanProject(proj.id)}
                            className="rounded px-2.5 py-1 text-xs text-ink-300 hover:bg-ink-800 hover:text-ink-100 disabled:opacity-40 transition-colors inline-flex items-center gap-1"
                            title={proj.latest_run?.status === 'completed' ? 'Rescan Codebase' : 'Scan Codebase'}
                          >
                            {scanningProjectId === proj.id ? (
                              <LoaderCircle className="h-3.5 w-3.5 animate-spin text-iris-300" />
                            ) : proj.latest_run?.status === 'completed' ? (
                              <>
                                <RotateCcw className="h-3.5 w-3.5" />
                                <span>Rescan</span>
                              </>
                            ) : (
                              <>
                                <Play className="h-3.5 w-3.5 text-iris-300" />
                                <span className="font-medium text-iris-300">Scan</span>
                              </>
                            )}
                          </button>
                        )}
                        <button
                          type="button"
                          onClick={() => setDetailsProject(proj)}
                          className="rounded px-2.5 py-1 text-xs text-ink-400 hover:bg-ink-800 hover:text-ink-200 transition-colors"
                        >
                          Details
                        </button>
                        <button
                          type="button"
                          onClick={() => setDeleteTarget(proj)}
                          className="rounded p-1 text-ink-400 hover:bg-danger/10 hover:text-danger transition-colors"
                          title="Delete Project"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Project Details Modal */}
      {detailsProject && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink-950/80 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
        >
          <div className="relative max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-ink-700/80 bg-ink-900 p-6 shadow-2xl">
            <button
              type="button"
              onClick={() => setDetailsProject(null)}
              className="absolute right-4 top-4 rounded-lg p-1.5 text-ink-400 hover:bg-ink-800 hover:text-ink-100"
              aria-label="Close details"
            >
              <X className="h-5 w-5" />
            </button>

            <div>
              <p className="text-xs uppercase tracking-wider text-ink-400">Project Details</p>
              <h3 className="mt-1 text-lg font-semibold text-ink-50">{detailsProject.name}</h3>
            </div>

            <div className="mt-5 space-y-4 text-xs">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-ink-800 bg-ink-850 p-3">
                  <p className="text-ink-400">Primary Language</p>
                  <p className="mt-1 font-semibold uppercase text-ink-100">
                    {detailsProject.primary_language || 'None'}
                  </p>
                </div>
                <div className="rounded-xl border border-ink-800 bg-ink-850 p-3">
                  <p className="text-ink-400">Source Files</p>
                  <p className="mt-1 font-mono text-base font-semibold text-ink-100">
                    {detailsProject.stats?.source_files ?? 0}
                  </p>
                </div>
                <div className="rounded-xl border border-ink-800 bg-ink-850 p-3">
                  <p className="text-ink-400">Total Files</p>
                  <p className="mt-1 font-mono text-base font-semibold text-ink-100">
                    {detailsProject.stats?.total_files ?? 0}
                  </p>
                </div>
                <div className="rounded-xl border border-ink-800 bg-ink-850 p-3">
                  <p className="text-ink-400">Size</p>
                  <p className="mt-1 font-mono text-sm font-semibold text-ink-100">
                    {formatBytes(detailsProject.stats?.total_size_bytes)}
                  </p>
                </div>
              </div>

              <div className="rounded-xl border border-ink-800 bg-ink-850 p-4">
                <h4 className="font-semibold text-ink-100">Source Reference</h4>
                <p className="mt-1 font-mono text-xs text-ink-300 break-all">
                  {detailsProject.source_reference || 'N/A'}
                </p>
              </div>

              <div className="rounded-xl border border-ink-700/60 bg-ink-850 p-4">
                <div className="flex gap-2.5">
                  <Info className="mt-0.5 h-4 w-4 shrink-0 text-iris-300" aria-hidden="true" />
                  <div>
                    <p className="font-semibold text-ink-100">Compatibility Guidance</p>
                    <p className="mt-1 leading-relaxed text-ink-300">
                      {detailsProject.compatibility?.message}
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-6 flex items-center justify-between gap-3">
              {detailsProject.latest_run?.status === 'completed' ? (
                <div className="flex items-center gap-2">
                  <Link
                    to={`/projects/${detailsProject.id}/metrics`}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-iris-500 px-4 py-2 text-xs font-semibold text-white hover:bg-iris-600 transition-colors"
                  >
                    <BarChart3 className="h-4 w-4" />
                    Open Metrics Explorer
                  </Link>
                  <Link
                    to={`/reports?project=${detailsProject.id}`}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-ink-700 bg-ink-800 px-4 py-2 text-xs font-semibold text-ink-200 hover:border-iris-400 hover:text-iris-300 transition-colors"
                  >
                    <FileText className="h-4 w-4" />
                    View Audit Report
                  </Link>
                  <button
                    type="button"
                    onClick={() => {
                      const p = detailsProject
                      setDetailsProject(null)
                      handleDownloadMetrics(p)
                    }}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-ink-700 bg-ink-800 px-4 py-2 text-xs font-semibold text-ink-200 hover:border-iris-400 hover:text-iris-300 transition-colors"
                  >
                    <Download className="h-4 w-4" />
                    Export Metrics CSV
                  </button>
                </div>
              ) : (detailsProject.primary_language === 'java' || detailsProject.primary_language === 'python') ? (
                <Button
                  variant="primary"
                  icon={Play}
                  loading={scanningProjectId === detailsProject.id}
                  onClick={async () => {
                    const pid = detailsProject.id
                    setDetailsProject(null)
                    await handleScanProject(pid)
                  }}
                >
                  Scan Codebase Now
                </Button>
              ) : (
                <div />
              )}
              <Button variant="secondary" onClick={() => setDetailsProject(null)}>
                Close
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink-950/80 p-4 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
        >
          <div className="relative w-full max-w-md rounded-2xl border border-danger/40 bg-ink-900 p-6 shadow-2xl">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-danger/15 text-danger">
                <AlertTriangle className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <h3 className="text-base font-semibold text-ink-50">Delete Project Codebase</h3>
                <p className="text-xs text-ink-400">This action cannot be undone.</p>
              </div>
            </div>

            <p className="mt-4 text-xs leading-relaxed text-ink-200">
              Are you sure you want to delete <strong className="text-ink-50">&ldquo;{deleteTarget.name}&rdquo;</strong>?
              This will permanently delete the project database entry and safely remove all of its extracted files from disk.
            </p>

            <div className="mt-6 flex justify-end gap-3">
              <Button variant="secondary" disabled={isDeleting} onClick={() => setDeleteTarget(null)}>
                Cancel
              </Button>
              <Button
                variant="primary"
                loading={isDeleting}
                onClick={handleDeleteConfirm}
                className="!bg-danger !text-white hover:!bg-danger/90"
              >
                Delete Permanently
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
