import axios, { type AxiosRequestConfig } from 'axios'
import type { TokenResponse, User } from '../types/api'

const ACCESS_TOKEN_KEY = 'sf_access_token'
const REFRESH_TOKEN_KEY = 'sf_refresh_token'
const USER_KEY = 'sf_user'

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: { 'Content-Type': 'application/json' },
  timeout: 15_000,
})

export function getAccessToken(): string | null {
  return sessionStorage.getItem(ACCESS_TOKEN_KEY)
}

export function getStoredUser(): User | null {
  try {
    return JSON.parse(sessionStorage.getItem(USER_KEY) || 'null') as User | null
  } catch {
    return null
  }
}

export function setAuthSession(tokens: TokenResponse): void {
  sessionStorage.setItem(ACCESS_TOKEN_KEY, tokens.access_token)
  sessionStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh_token)
  sessionStorage.setItem(USER_KEY, JSON.stringify(tokens.user))
}

export function clearAuthSession(): void {
  sessionStorage.removeItem(ACCESS_TOKEN_KEY)
  sessionStorage.removeItem(REFRESH_TOKEN_KEY)
  sessionStorage.removeItem(USER_KEY)
}

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = sessionStorage.getItem(REFRESH_TOKEN_KEY)
  if (!refreshToken) return null

  if (!refreshPromise) {
    refreshPromise = axios
      .post<TokenResponse>(
        `${API_BASE_URL}/auth/refresh`,
        { refresh_token: refreshToken },
        { headers: { 'Content-Type': 'application/json' }, timeout: 15_000 },
      )
      .then(({ data }) => {
        setAuthSession(data)
        return data.access_token
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null
      })
  }

  return refreshPromise
}

api.interceptors.request.use((config) => {
  const token = getAccessToken()
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

type RetryableConfig = AxiosRequestConfig & { _retry?: boolean }

api.interceptors.response.use((response) => response, async (error) => {
  const originalRequest = error.config as RetryableConfig | undefined
  const requestUrl = originalRequest?.url || ''
  const isAuthEndpoint = requestUrl.includes('/auth/login') || requestUrl.includes('/auth/refresh')

  if (error.response?.status === 401 && originalRequest && !originalRequest._retry && !isAuthEndpoint) {
    originalRequest._retry = true
    const newAccessToken = await refreshAccessToken()
    if (newAccessToken) {
      originalRequest.headers = { ...originalRequest.headers, Authorization: `Bearer ${newAccessToken}` }
      return api.request(originalRequest)
    }

    clearAuthSession()
    window.dispatchEvent(new Event('sf:unauthorized'))
  } else if (error.response?.status === 401 && !isAuthEndpoint) {
    clearAuthSession()
    window.dispatchEvent(new Event('sf:unauthorized'))
  }

  return Promise.reject(error)
})

export function errorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as {
      error?: { message?: unknown; details?: Array<{ field?: string; message?: string }> }
      detail?: unknown
    } | undefined
    const details = data?.error?.details
    if (Array.isArray(details) && details.length > 0) {
      const first = details[0]
      if (first?.message) {
        return first.field ? `${first.field.replace(/^body\./, '')}: ${first.message}` : first.message
      }
    }
    const backendMessage = data?.error?.message
    if (typeof backendMessage === 'string' && backendMessage.trim()) return backendMessage
    if (typeof data?.detail === 'string' && data.detail.trim()) return data.detail
    return error.message || 'Unable to reach the ERP API.'
  }
  return 'Something went wrong. Please try again.'
}
