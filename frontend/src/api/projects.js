import { apiFetch } from './client'

/** POST /api/projects/upload/  ->  Project object */
export function uploadProject(formData) {
  return apiFetch('/projects/upload/', { method: 'POST', body: formData })
}

/** POST /api/projects/import-github/  ->  Project object */
export function importGithubProject(payload) {
  return apiFetch('/projects/import-github/', {
    method: 'POST',
    body: payload,
  })
}

/** GET /api/projects/  ->  Array of Project objects */
export function listProjects() {
  return apiFetch('/projects/')
}

/** GET /api/projects/:id/  ->  Project object */
export function getProject(id) {
  return apiFetch(`/projects/${id}/`)
}

/** DELETE /api/projects/:id/  ->  { message } */
export function deleteProject(id) {
  return apiFetch(`/projects/${id}/`, { method: 'DELETE' })
}

/** POST /api/projects/:id/scan/  ->  Scan summary and run details */
export function scanProject(id) {
  return apiFetch(`/projects/${id}/scan/`, { method: 'POST' })
}

/** GET /api/projects/:id/modules/  ->  Paginated modules and metrics */
export function getProjectModules(id, params = {}) {
  const query = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      query.set(key, value)
    }
  })
  const qs = query.toString() ? `?${query.toString()}` : ''
  return apiFetch(`/projects/${id}/modules/${qs}`)
}

/** GET /api/projects/dashboard-summary/  ->  Aggregated KPIs, high-complexity classes, and recent scans */
export function getDashboardSummary() {
  return apiFetch('/projects/dashboard-summary/')
}

/** GET /api/projects/:id/report/  ->  Full project audit report data */
export function getProjectReport(id) {
  return apiFetch(`/projects/${id}/report/`)
}



