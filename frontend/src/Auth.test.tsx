import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { LoginPage, ProfilePage, RegisterPage } from './Auth'
import AdminPanel from './Admin'
import { authSession } from './auth-api'

// Тестовые учётные записи вымышленные; сервер подменён fetch-заглушкой.
const admin = { id: 1, username: 'boss', email: 'boss@academy.test', name: 'Тестовый Админ', role: 'admin' }
const student = { id: 2, username: 'student', email: 'student@academy.test', name: 'Студент', role: 'user' }
const reply = (status: number, body: unknown) => ({ ok: status < 400, status, json: async () => body })

afterEach(() => { cleanup(); vi.unstubAllGlobals(); sessionStorage.clear(); window.location.hash = '' })

test('вход по логину сохраняет токен и открывает панель администратора', async () => {
  const fetch = vi.fn(async () => reply(200, { access_token: 'token-1', user: admin }))
  vi.stubGlobal('fetch', fetch)
  render(<LoginPage />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Логин или email'), 'boss')
  await user.type(screen.getByLabelText('Пароль'), 'Admin2026')
  await user.click(screen.getByRole('button', { name: 'Войти' }))
  await vi.waitFor(() => expect(window.location.hash).toBe('#admin'))
  expect(JSON.parse((fetch.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)).toEqual({ login: 'boss', password: 'Admin2026' })
  expect(authSession()?.user.role).toBe('admin')
})

test('неверный пароль показывает ошибку сервера и не сохраняет сессию', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => reply(401, { detail: 'Неверный логин или пароль' })))
  render(<LoginPage />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Логин или email'), 'boss')
  await user.type(screen.getByLabelText('Пароль'), 'Wrong2026')
  await user.click(screen.getByRole('button', { name: 'Войти' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Неверный логин или пароль')
  expect(authSession()).toBeNull()
})

test('регистрация проверяет поля до отправки на сервер', async () => {
  const fetch = vi.fn()
  vi.stubGlobal('fetch', fetch)
  render(<RegisterPage />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Имя и фамилия'), 'Студент')
  await user.type(screen.getByLabelText('Логин'), 'a b')
  await user.click(screen.getByRole('button', { name: 'Создать аккаунт' }))
  expect(screen.getByRole('alert')).toHaveTextContent('Логин: 3–32 символа')
  await user.clear(screen.getByLabelText('Логин')); await user.type(screen.getByLabelText('Логин'), 'student')
  await user.type(screen.getByLabelText('Email'), 'student@academy.test')
  await user.type(screen.getByLabelText('Пароль (от 8 символов, буквы и цифры)'), 'Ielts2026')
  await user.type(screen.getByLabelText('Повторите пароль'), 'Ielts2025')
  await user.click(screen.getByRole('button', { name: 'Создать аккаунт' }))
  expect(screen.getByRole('alert')).toHaveTextContent('Пароли не совпадают')
  expect(fetch).not.toHaveBeenCalled()
})

test('обычный пользователь не видит панель администратора', () => {
  sessionStorage.setItem('academy-auth-v1', JSON.stringify({ token: 't', user: student }))
  vi.stubGlobal('fetch', vi.fn())
  render(<AdminPanel />)
  expect(screen.getByRole('alert')).toHaveTextContent('Доступ запрещён')
})

test('профиль показывает расчёт прогресса словаря и выход удаляет токен', async () => {
  sessionStorage.setItem('academy-auth-v1', JSON.stringify({ token: 't', user: student }))
  const fetch = vi.fn(async (url: string) => url.endsWith('/words/stats')
    ? reply(200, { total: 4, learned: 1, remaining: 3, learned_percent: 25, average_difficulty: 3, by_skill: [{ skill: 'reading', total: 4, learned: 1, learned_percent: 25 }] })
    : reply(200, { signed_out: true }))
  vi.stubGlobal('fetch', fetch)
  render(<ProfilePage />)
  expect(await screen.findByText('Осталось изучить')).toBeVisible()
  expect(screen.getByText('Изучено из 4')).toBeVisible()
  await userEvent.setup().click(screen.getByRole('button', { name: 'Выйти из аккаунта' }))
  await vi.waitFor(() => expect(authSession()).toBeNull())
  expect(fetch.mock.calls.some(call => call[0] === '/api/mobile/auth/logout')).toBe(true)
})

test('администратор видит статистику и список пользователей', async () => {
  sessionStorage.setItem('academy-auth-v1', JSON.stringify({ token: 't', user: admin }))
  const stats = { users: { total: 2, admins: 1, regular: 1, active: 2, blocked: 0, new_last_7_days: 2, logged_in_last_7_days: 1, activity_percent: 50 }, sessions: { active: 1 },
    words: { total: 2, learned: 1, remaining: 1, learned_percent: 50, per_user: 1, by_skill: [] }, registrations: [{ date: '2026-12-08', count: 2 }], top_users: [] }
  const users = [{ ...admin, is_active: true, created_at: '2026-12-08T10:00:00Z', last_login_at: null, words: 0, learned: 0, learned_percent: 0 },
    { ...student, is_active: true, created_at: '2026-12-08T10:00:00Z', last_login_at: null, words: 2, learned: 1, learned_percent: 50 }]
  vi.stubGlobal('fetch', vi.fn(async (url: string) => reply(200, url.includes('/admin/stats') ? stats : users)))
  render(<AdminPanel />)
  expect(await screen.findByText('Пользователей · админов 1')).toBeVisible()
  expect(screen.getByText('1 / 2 (50%)')).toBeVisible()
  expect(screen.getByRole('combobox', { name: 'Роль boss' })).toBeDisabled()  // себя понизить нельзя
})
