/**
 * Utilities for exporting source-code metrics and audit report data.
 * Produces standard RFC-4180 CSV files without breaking comment headers.
 */

/**
 * Sanitize project or dataset name for clean, safe filenames in downloads.
 * Preserves alphanumeric characters, dashes, and underscores.
 */
export function sanitizeFilename(name, fallback = 'project') {
  if (!name || typeof name !== 'string') return fallback
  const cleaned = name
    .trim()
    .replace(/\.csv$/i, '')
    .replace(/[\s/\\:*?"<>|.]+/g, '_')
    .replace(/[^a-zA-Z0-9_-]/g, '')
    .replace(/_+/g, '_')
    .replace(/^_+|_+$/g, '')
  return cleaned || fallback
}

/**
 * Trigger file download from a Blob by creating an object URL.
 * Synchronously triggers the link click within user gesture context and releases the URL.
 */
export function triggerFileDownload(blob, filename) {
  let safeFilename = filename || 'metrics.csv'
  if (!safeFilename.toLowerCase().endsWith('.csv') && !safeFilename.toLowerCase().endsWith('.json')) {
    safeFilename = `${safeFilename}.csv`
  }

  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', safeFilename)
  link.style.display = 'none'
  document.body.appendChild(link)
  link.click()

  setTimeout(() => {
    if (link.parentNode) {
      link.parentNode.removeChild(link)
    }
    window.URL.revokeObjectURL(url)
  }, 1000)
}

export const triggerBlobDownload = triggerFileDownload

/**
 * Trigger file download for text/csv/json content via a Blob.
 */
export function triggerTextDownload(content, filename, mimeType = 'text/csv;charset=utf-8') {
  let safeFilename = filename || 'metrics.csv'
  if (!safeFilename.toLowerCase().endsWith('.csv') && !safeFilename.toLowerCase().endsWith('.json')) {
    safeFilename = `${safeFilename}.csv`
  }

  const blob = new Blob([content], { type: mimeType })
  triggerFileDownload(blob, safeFilename)
}

/**
 * Download project metrics CSV directly from the backend endpoint which sets
 * Content-Disposition: attachment; filename="<ProjectName>_metrics.csv".
 */
export async function downloadProjectMetricsFromBackend(projectId, fallbackName = 'project') {
  const apiBase = import.meta.env.VITE_API_BASE_URL || '/api'
  const response = await fetch(`${apiBase}/projects/${projectId}/export-csv/`)
  if (!response.ok) {
    let err = `Failed to download metrics (HTTP ${response.status})`
    try {
      const json = await response.json()
      if (json.error) err = json.error
    } catch {
      // ignore
    }
    throw new Error(err)
  }

  let filename = `${sanitizeFilename(fallbackName)}_metrics.csv`
  const disposition = response.headers.get('content-disposition') || response.headers.get('Content-Disposition')
  if (disposition && disposition.includes('filename=')) {
    const match = disposition.match(/filename\*?=(?:UTF-8'')?["']?([^"';]+)["']?/i)
    if (match && match[1]) {
      filename = decodeURIComponent(match[1].trim())
    }
  }

  if (!filename.toLowerCase().endsWith('.csv')) {
    filename = `${filename}.csv`
  }

  const blob = await response.blob()
  triggerFileDownload(blob, filename)
}

/**
 * Download project 18-feature ML screened metrics CSV directly from the backend endpoint.
 * Sets Content-Disposition: attachment; filename="<ProjectName>_ml_screened.csv".
 */
export async function downloadProjectMlScreenedCsvFromBackend(projectId, fallbackName = 'project') {
  const apiBase = import.meta.env.VITE_API_BASE_URL || '/api'
  const response = await fetch(`${apiBase}/projects/${projectId}/export-ml-csv/`)
  if (!response.ok) {
    let err = `Failed to download ML screened metrics (HTTP ${response.status})`
    try {
      const json = await response.json()
      if (json.error) err = json.error
    } catch {
      // ignore
    }
    throw new Error(err)
  }

  let filename = `${sanitizeFilename(fallbackName)}_ml_screened.csv`
  const disposition = response.headers.get('content-disposition') || response.headers.get('Content-Disposition')
  if (disposition && disposition.includes('filename=')) {
    const match = disposition.match(/filename\*?=(?:UTF-8'')?["']?([^"';]+)["']?/i)
    if (match && match[1]) {
      filename = decodeURIComponent(match[1].trim())
    }
  }

  if (!filename.toLowerCase().endsWith('.csv')) {
    filename = `${filename}.csv`
  }

  const blob = await response.blob()
  triggerFileDownload(blob, filename)
}

/**
 * Export extracted codebase metrics to standard CSV format.
 * Header on row 1, no comment rows, clean UTF-8 encoding.
 */
export function exportMetricsToCsv(reportOrModulesData, projectName = 'project') {
  const isJava = (reportOrModulesData.primary_language || '').toLowerCase() === 'java'
  const isPython = (reportOrModulesData.primary_language || '').toLowerCase() === 'python'
  const modules = reportOrModulesData.all_modules || reportOrModulesData.results || []

  if (!modules || modules.length === 0) {
    throw new Error('No extracted modules or metrics available to export for this project.')
  }

  const javaColumns = [
    'loc',
    'sloc',
    'methods',
    'npm',
    'max_cc',
    'avg_cc',
    'amc',
    'cbo_approx',
    'dam',
    'moa',
    'dit_local',
    'noc_local',
  ]

  const pythonColumns = [
    'python_loc',
    'python_sloc',
    'python_methods',
    'python_fields',
    'python_max_cc',
    'python_avg_cc',
    'python_imports',
    'python_classes',
    'python_functions',
  ]

  const metricCols = isJava ? javaColumns : isPython ? pythonColumns : []

  const headers = [
    'name',
    'module_path',
    'module_type',
    'primary_language',
    ...metricCols,
  ]

  const escapeCsv = (val) => {
    if (val === null || val === undefined) return ''
    const str = String(val)
    if (str.includes(',') || str.includes('"') || str.includes('\n') || str.includes('\r')) {
      return `"${str.replace(/"/g, '""')}"`
    }
    return str
  }

  const rows = modules.map((m) => {
    const metrics = m.metrics || {}
    const cleanPath = (m.module_path || '').replace(/\\/g, '/')
    const basename = cleanPath.split('/').pop() || ''
    let className = basename
    if (basename.toLowerCase().endsWith('.java')) {
      className = basename.slice(0, -5)
    } else if (basename.toLowerCase().endsWith('.py')) {
      className = basename.slice(0, -3)
    } else if (basename.includes('.')) {
      className = basename.split('.').pop()
    }

    const baseRow = [
      escapeCsv(className),
      escapeCsv(m.module_path || ''),
      escapeCsv(m.module_type || ''),
      escapeCsv(reportOrModulesData.primary_language || ''),
    ]

    const metricVals = metricCols.map((col) => {
      const v = metrics[col]
      return v !== undefined && v !== null ? v : ''
    })

    return [...baseRow, ...metricVals].join(',')
  })

  const csvContent = [headers.join(','), ...rows].join('\r\n')
  const safeName = sanitizeFilename(reportOrModulesData.project_name || projectName || 'project')
  const filename = `${safeName}_metrics.csv`
  triggerTextDownload(csvContent, filename, 'text/csv;charset=utf-8')
}

/**
 * Export structured project audit report as formatted JSON.
 */
export function exportReportToJson(reportData, projectName = 'project') {
  if (!reportData) throw new Error('No report data available to export.')
  const jsonStr = JSON.stringify(reportData, null, 2)
  const safeName = sanitizeFilename(projectName || reportData.project_name || 'project')
  triggerTextDownload(jsonStr, `${safeName}_audit_report.json`, 'application/json;charset=utf-8')
}

