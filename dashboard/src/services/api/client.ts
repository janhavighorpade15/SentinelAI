import axios, { AxiosError, type AxiosInstance } from 'axios'
import { clearSessionTokens, getAccessToken, getRefreshToken, setSessionTokens } from '@/services/auth/session'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'
const API_TIMEOUT = Number(import.meta.env.VITE_API_TIMEOUT ?? 10000)

export function resolveApiUrl(path?: string | null): string {
  if (!path) {
    return ''
  }
  if (/^https?:\/\//i.test(path)) {
    return path
  }
  return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`
}

export function resolveAuthenticatedMediaUrl(path?: string | null): string {
  const url = resolveApiUrl(path)
  if (!url) {
    return ''
  }
  const token = getAccessToken()
  if (!token) {
    return url
  }
  const target = new URL(url)
  target.searchParams.set('token', token)
  return target.toString()
}

function emitApiError(message: string) {
  window.dispatchEvent(new CustomEvent('dashboard:api-error', { detail: { message } }))
}

export const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: API_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
})

apiClient.interceptors.request.use((config) => {
  const token = getAccessToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const status = error.response?.status
    const originalRequest = error.config as (typeof error.config & { _retry?: boolean }) | undefined

    if (status === 401 && !window.location.pathname.startsWith('/login') && originalRequest && !originalRequest._retry) {
      const refreshToken = getRefreshToken()
      if (refreshToken) {
        originalRequest._retry = true
        try {
          const refreshResponse = await axios.post(
            `${API_BASE_URL}/api/v1/auth/refresh`,
            { refresh_token: refreshToken },
            { timeout: API_TIMEOUT, headers: { 'Content-Type': 'application/json' } },
          )

          const refreshed = refreshResponse.data as {
            access_token: string
            refresh_token: string
            token_type?: string
          }

          if (refreshed.access_token && refreshed.refresh_token) {
            setSessionTokens({
              accessToken: refreshed.access_token,
              refreshToken: refreshed.refresh_token,
              tokenType: refreshed.token_type,
            })

            originalRequest.headers = originalRequest.headers ?? {}
            originalRequest.headers.Authorization = `Bearer ${refreshed.access_token}`
            return apiClient(originalRequest)
          }
        } catch {
          // Fall through to forced logout path.
        }
      }

      clearSessionTokens()
      window.location.assign('/login')
    }

    if (status && status >= 500) {
      emitApiError('Server error while contacting backend API.')
    } else if (status && status >= 400) {
      emitApiError('Request could not be completed.')
    }

    if (import.meta.env.DEV) {
      console.debug('API interceptor error', status, error.message)
    }

    return Promise.reject(error)
  },
)
