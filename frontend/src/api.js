// Thin wrapper around the CampusVision FastAPI backend.
// Every error carries a plain-English message the UI can show as is.

const BASE = import.meta.env.VITE_API_URL || ''

export const assetUrl = (path) => `${BASE}${path}`

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

const FALLBACK = {
  400: 'The server could not read that image. Try a PNG, JPEG or WEBP file.',
  404: 'That item no longer exists on the server. It may have been deleted.',
  422: 'Some settings or the sketch are not valid. Check them and try again.',
  429: 'Another render is still running. Wait for it to finish, then try again.',
  500: 'The render failed on the server. Check the backend terminal for details.',
  503: 'The AI model could not be loaded. Check the backend terminal, or start the backend in demo mode.',
}

function formatDetail(detail) {
  if (typeof detail === 'string') return detail
  // FastAPI validation errors come as a list of {loc, msg}.
  if (Array.isArray(detail)) {
    return detail
      .map((d) => `${(d.loc || []).slice(1).join('.') || 'input'}: ${d.msg}`)
      .join('; ')
  }
  return ''
}

async function request(path, options) {
  let res
  try {
    res = await fetch(`${BASE}${path}`, options)
  } catch {
    throw new ApiError(
      0,
      'Cannot reach the backend. Start it with: python -m uvicorn app.main:create_app --factory --app-dir backend --port 8000',
    )
  }
  if (!res.ok) {
    let detail = ''
    try {
      const body = await res.json()
      detail = formatDetail(body.detail)
    } catch {
      /* response had no JSON body */
    }
    throw new ApiError(res.status, detail || FALLBACK[res.status] || `Request failed (${res.status}).`)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  health: () => request('/api/health'),
  options: () => request('/api/options'),
  upload: (file) => {
    const body = new FormData()
    body.append('file', file)
    return request('/api/upload', { method: 'POST', body })
  },
  history: ({ q = '', limit = 12, offset = 0 } = {}) => {
    const params = new URLSearchParams({ limit, offset })
    if (q.trim()) params.set('q', q.trim())
    return request(`/api/history?${params}`)
  },
  historyItem: (id) => request(`/api/history/${id}`),
  deleteHistory: (id) => request(`/api/history/${id}`, { method: 'DELETE' }),
  generate: (payload) =>
    request('/api/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
}
