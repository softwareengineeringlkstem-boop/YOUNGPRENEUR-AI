export class APIError extends Error {
  constructor(message, status = 0, code = 'UNKNOWN') {
    super(message);
    this.name = 'APIError';
    this.status = status;
    this.code = code;
  }
}

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api/v1';
let csrfToken = null;

async function ensureCsrfToken() {
  if (csrfToken) return csrfToken;
  const response = await fetch(`${apiBaseUrl}/auth/csrf`, { credentials: 'include', headers: { Accept: 'application/json' } });
  if (!response.ok) throw new APIError('A security token could not be prepared.', response.status, 'CSRF_ERROR');
  const payload = await response.json();
  csrfToken = payload?.csrf_token || null;
  if (!csrfToken) throw new APIError('A security token could not be prepared.', 0, 'CSRF_ERROR');
  return csrfToken;
}

export async function apiRequest(path, options = {}) {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), options.timeoutMs || 15000);

  try {
    const method = String(options.method || 'GET').toUpperCase();
    const headers = { Accept: 'application/json', ...(options.headers || {}) };
    if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
      headers['X-CSRFToken'] = await ensureCsrfToken();
    }
    const response = await fetch(`${apiBaseUrl}${path}`, {
      ...options,
      method,
      credentials: 'include',
      headers,
      signal: controller.signal,
    });

    let payload = null;
    try { payload = await response.json(); } catch { payload = null; }

    if (!response.ok) {
      const code = payload?.error?.code || 'REQUEST_FAILED';
      throw new APIError(payload?.error?.message || 'The request could not be completed.', response.status, code);
    }
    return payload;
  } catch (error) {
    if (error instanceof APIError) throw error;
    if (error.name === 'AbortError') throw new APIError('The request timed out.', 0, 'TIMEOUT');
    throw new APIError('A network connection could not be established.', 0, 'NETWORK_ERROR');
  } finally {
    window.clearTimeout(timeout);
  }
}

export { apiBaseUrl };
