import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { LoginPage, ProfilePage, RegisterPage } from './Auth'
import AdminPanel from './Admin'
import { authSession, storeSession } from './auth-api'

// Тестовые учётные записи вымышленные; сервер подменён fetch-заглушкой.
const admin = { id: 1, username: 'boss', email: 'boss@gek.test', name: 'Тестовый Админ', role: 'admin', member_id: null }
const member = { id: 2, username: 'member', email: 'member@gek.test', name: 'Член Комиссии', role: 'member', member_id: null }
const reply = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body, headers: new Headers() })

afterEach(() => { cleanup(); vi.unstubAllGlobals(); sessionStorage.clear(); window.location.hash = '' })

test('вход по логину сохраняет токен и открывает панель администратора', async () => {
  const fetch = vi.fn(async () => reply(200, { access_token: 'token-1', user: admin }))
  vi.stubGlobal('fetch', fetch)
  render(<LoginPage />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Логин или email'), 'boss')
  await user.type(screen.getByLabelText('Пароль'), 'Admin2026')
  await user.click(screen.getByRole('button', { name: /Войти/ }))
  await vi.waitFor(() => expect(window.location.hash).toBe('#admin'))
  const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
  expect(url).toBe('/api/auth/login')
  expect(JSON.parse(init.body as string)).toEqual({ login: 'boss', password: 'Admin2026' })
  expect(authSession()?.user.role).toBe('admin')
})

test('член комиссии после входа попадает на экран заседания', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => reply(200, { access_token: 'token-2', user: { ...member, member_id: 3 } })))
  render(<LoginPage />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Логин или email'), 'member')
  await user.type(screen.getByLabelText('Пароль'), 'Gek2026pass')
  await user.click(screen.getByRole('button', { name: /Войти/ }))
  await vi.waitFor(() => expect(window.location.hash).toBe('#session'))
})

test('неверный пароль показывает ошибку сервера и не сохраняет сессию', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => reply(401, { detail: 'Неверный логин или пароль' })))
  render(<LoginPage />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Логин или email'), 'boss')
  await user.type(screen.getByLabelText('Пароль'), 'Wrong2026')
  await user.click(screen.getByRole('button', { name: /Войти/ }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Неверный логин или пароль')
  expect(authSession()).toBeNull()
})

test('регистрация проверяет поля до отправки на сервер', async () => {
  const fetch = vi.fn(async () => reply(201, { access_token: 'token-3', user: member }))
  vi.stubGlobal('fetch', fetch)
  render(<RegisterPage />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Фамилия и инициалы'), 'Член Комиссии')
  await user.type(screen.getByLabelText('Логин'), 'a b')
  await user.click(screen.getByRole('button', { name: /Создать аккаунт/ }))
  expect(screen.getByRole('alert')).toHaveTextContent('Логин: 3–32 символа')
  await user.clear(screen.getByLabelText('Логин')); await user.type(screen.getByLabelText('Логин'), 'member')
  await user.type(screen.getByLabelText('Email'), 'member@gek.test')
  await user.type(screen.getByLabelText('Пароль (от 8 символов, буквы и цифры)'), 'onlyletters')
  await user.type(screen.getByLabelText('Повторите пароль'), 'onlyletters')
  await user.click(screen.getByRole('button', { name: /Создать аккаунт/ }))
  expect(screen.getByRole('alert')).toHaveTextContent('буквы и цифры')
  expect(fetch).not.toHaveBeenCalled()
  await user.clear(screen.getByLabelText('Пароль (от 8 символов, буквы и цифры)')); await user.type(screen.getByLabelText('Пароль (от 8 символов, буквы и цифры)'), 'Gek2026pass')
  await user.clear(screen.getByLabelText('Повторите пароль')); await user.type(screen.getByLabelText('Повторите пароль'), 'Gek2026pass')
  await user.click(screen.getByRole('button', { name: /Создать аккаунт/ }))
  await vi.waitFor(() => expect(window.location.hash).toBe('#me'))
  expect((fetch.mock.calls[0] as unknown as [string])[0]).toBe('/api/auth/register')
})

test('профиль непривязанного члена комиссии предупреждает о привязке', () => {
  storeSession({ token: 't', user: member as never })
  render(<ProfilePage />)
  expect(screen.getByText('Член комиссии', { selector: '.tag' })).toBeInTheDocument()
  expect(screen.getByRole('status')).toHaveTextContent('не связан с членом комиссии')
})

test('админ-панель закрыта для не-администратора', () => {
  storeSession({ token: 't', user: { ...member, role: 'secretary' } as never })
  vi.stubGlobal('fetch', vi.fn())
  render(<AdminPanel />)
  expect(screen.getByRole('alert')).toHaveTextContent('Доступ запрещён')
  expect(screen.getByRole('alert')).toHaveTextContent('Секретарь')
})

test('истёкший токен (401) удаляет сессию из браузера', async () => {
  storeSession({ token: 'old', user: admin as never })
  vi.stubGlobal('fetch', vi.fn(async () => reply(401, { detail: 'Сессия истекла' })))
  const { apiFetch } = await import('./auth-api')
  await expect(apiFetch('/overview')).rejects.toThrow('Сессия истекла')
  expect(authSession()).toBeNull()
})
