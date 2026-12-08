import { useEffect, useState } from 'react'

// Вход по логину и паролю (общая система авторизации сайта и мобильного приложения).
// Токен хранится в sessionStorage: закрытие вкладки = выход. Пароль не сохраняется нигде.
export type Role = 'user' | 'admin'
export type AuthUser = { id: number; username: string | null; email: string; name: string; role: Role }
export type AuthSession = { token: string; user: AuthUser }
type TokenResponse = { access_token: string; user: AuthUser }

const KEY = 'academy-auth-v1'
export const AUTH_CHANGED = 'academy-auth-changed'

export function authSession(): AuthSession | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(KEY) || 'null')
    return value && typeof value.token === 'string' && value.user ? value : null
  } catch { return null }
}

function store(session: AuthSession | null) {
  try { if (session) sessionStorage.setItem(KEY, JSON.stringify(session)); else sessionStorage.removeItem(KEY) }
  catch { /* Без sessionStorage вход действует до перезагрузки страницы. */ }
  window.dispatchEvent(new Event(AUTH_CHANGED))
}

export class AuthError extends Error {
  constructor(message: string, readonly status: number) { super(message) }
}

// Pydantic возвращает 422 со списком ошибок: показываем их человеку одной строкой.
function detailText(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(item => String(item?.msg ?? '').replace(/^Value error, /, '')).filter(Boolean).join('. ') || 'Проверьте введённые данные'
  return 'Не удалось выполнить запрос'
}

export async function authFetch<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  const headers: Record<string, string> = { 'X-Academy-Request': '1' }
  const session = authSession()
  if (session) headers.Authorization = `Bearer ${session.token}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method: options.method ?? (options.body === undefined ? 'GET' : 'POST'), headers, credentials: 'same-origin',
      body: options.body === undefined ? undefined : JSON.stringify(options.body), cache: 'no-store',
    })
  } catch { throw new AuthError('Нет связи с сервером Academy AI. Проверьте, что он запущен.', 0) }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && session && !path.startsWith('/mobile/auth/login')) store(null)
    throw new AuthError(detailText(data?.detail), response.status)
  }
  return data as T
}

export async function signIn(login: string, password: string) {
  const result = await authFetch<TokenResponse>('/mobile/auth/login', { body: { login: login.trim(), password } })
  store({ token: result.access_token, user: result.user })
  return result.user
}

export async function signUp(fields: { username: string; email: string; name: string; password: string }) {
  const result = await authFetch<TokenResponse>('/mobile/auth/register', { body: { ...fields, username: fields.username.trim(), email: fields.email.trim() } })
  store({ token: result.access_token, user: result.user })
  return result.user
}

export async function signOut() {
  try { await authFetch('/mobile/auth/logout', { method: 'POST' }) }
  catch { /* Токен уже недействителен — всё равно удаляем его из браузера. */ }
  store(null)
}

export function useAuth() {
  const [session, setSession] = useState(authSession)
  useEffect(() => {
    const update = () => setSession(authSession())
    window.addEventListener(AUTH_CHANGED, update)
    return () => window.removeEventListener(AUTH_CHANGED, update)
  }, [])
  return session
}

export const USERNAME = /^[a-z0-9][a-z0-9._-]{2,31}$/
export const EMAIL = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$/

export function passwordProblem(password: string): string {
  if (password.length < 8) return 'Пароль: минимум 8 символов'
  if (!/[A-Za-zА-Яа-яЁё]/.test(password) || !/\d/.test(password)) return 'Пароль должен содержать буквы и цифры'
  return ''
}
