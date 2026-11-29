const API_BASE_URL = import.meta.env.VITE_API_BASE_URL

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

/**
 * Fetch helper.
 * - `body` may be a plain object (sent as JSON) or FormData (sent as-is, for uploads).
 * - Failed requests throw ApiError carrying the backend's { "error": "..." } message.
 */
export async function apiFetch(path, options = {}) {
  const { body, headers, ...rest } = options
  const init = { ...rest, headers: { Accept: 'application/json', ...headers } }

  if (body !== undefined) {
    if (body instanceof FormData) {
      init.body = body
    } else {
      init.body = typeof body === 'string' ? body : JSON.stringify(body)
      init.headers['Content-Type'] = 'application/json'
    }
  }

  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init)
  } catch {
    throw new ApiError('Cannot reach the server. Check that the backend is running.', 0)
  }

  let data = null
  const text = await response.text()
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = null
    }
  }

  if (!response.ok) {
    throw new ApiError(
      data?.error || data?.detail || `Request failed (${response.status})`,
      response.status,
      data,
    )
  }
  return data
}