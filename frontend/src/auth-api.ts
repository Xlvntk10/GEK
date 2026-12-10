import { useEffect, useState } from 'react'

// Вход по логину и паролю (общая система авторизации сайта и мобильного приложения).
// Токен хранится в sessionStorage: закрытие вкладки = выход. Пароль не сохраняется нигде.
export type Role = 'admin' | 'chair' | 'secretary' | 'member'
export type AuthUser = { id: number; username: string; email: string; name: string; role: Role; member_id: number | null }
export type AuthSession = { token: string; user: AuthUser }
type TokenResponse = { access_token: string; user: AuthUser }

const KEY = 'gek-auth-v1'
export const AUTH_CHANGED = 'gek-auth-changed'

export const ROLE_NAMES: Record<Role, string> = {
  admin: 'Администратор', chair: 'Председатель ГЭК', secretary: 'Секретарь', member: 'Член комиссии',
}
export const roleName = (role: string) => ROLE_NAMES[role as Role] ?? role

export function authSession(): AuthSession | null {
  try {
    const value = JSON.parse(sessionStorage.getItem(KEY) || 'null')
    return value && typeof value.token === 'string' && value.user ? value : null
  } catch { return null }
}

export function storeSession(session: AuthSession | null) {
  try { if (session) sessionStorage.setItem(KEY, JSON.stringify(session)); else sessionStorage.removeItem(KEY) }
  catch { /* Без sessionStorage вход действует до перезагрузки страницы. */ }
  window.dispatchEvent(new Event(AUTH_CHANGED))
}

export class ApiError extends Error {
  constructor(message: string, readonly status: number) { super(message) }
}

// Pydantic возвращает 422 со списком ошибок: показываем их человеку одной строкой.
function detailText(detail: unknown): string {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map(item => String(item?.msg ?? '').replace(/^Value error, /, '')).filter(Boolean).join('. ') || 'Проверьте введённые данные'
  return 'Не удалось выполнить запрос'
}

export type Page<T> = { items: T; total: number }

async function request(path: string, options: { method?: string; body?: unknown } = {}) {
  const headers: Record<string, string> = {}
  const session = authSession()
  if (session) headers.Authorization = `Bearer ${session.token}`
  if (options.body !== undefined) headers['Content-Type'] = 'application/json'
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method: options.method ?? (options.body === undefined ? 'GET' : 'POST'), headers,
      body: options.body === undefined ? undefined : JSON.stringify(options.body), cache: 'no-store',
    })
  } catch { throw new ApiError('Нет связи с сервером АРМ ГЭК. Проверьте, что он запущен.', 0) }
  if (response.status === 204) return { response, data: undefined }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    // Токен истёк или отозван: забываем его, приложение покажет страницу входа.
    if (response.status === 401 && session && !path.startsWith('/auth/login')) storeSession(null)
    throw new ApiError(detailText(data?.detail), response.status)
  }
  return { response, data }
}

export async function apiFetch<T>(path: string, options: { method?: string; body?: unknown } = {}): Promise<T> {
  return (await request(path, options)).data as T
}

/** Список с общим количеством из заголовка X-Total-Count (пагинация на сервере). */
export async function apiPage<T>(path: string): Promise<Page<T>> {
  const { response, data } = await request(path)
  return { items: data as T, total: Number(response.headers?.get?.('x-total-count') ?? (Array.isArray(data) ? data.length : 0)) }
}

export async function signIn(login: string, password: string) {
  const result = await apiFetch<TokenResponse>('/auth/login', { body: { login: login.trim(), password } })
  storeSession({ token: result.access_token, user: result.user })
  return result.user
}

export async function signUp(fields: { username: string; email: string; name: string; password: string }) {
  const result = await apiFetch<TokenResponse>('/auth/register', { body: { ...fields, username: fields.username.trim(), email: fields.email.trim() } })
  storeSession({ token: result.access_token, user: result.user })
  return result.user
}

export async function signOut() {
  try { await apiFetch('/auth/logout', { method: 'POST' }) }
  catch { /* Токен уже недействителен — всё равно удаляем его из браузера. */ }
  storeSession(null)
}

/** Обновить данные пользователя (роль и привязку мог изменить администратор). */
export async function refreshMe() {
  const session = authSession()
  if (!session) return null
  const user = await apiFetch<AuthUser>('/auth/me')
  storeSession({ ...session, user })
  return user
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

export const errorText = (e: unknown) => e instanceof Error ? e.message : 'Ошибка запроса'
