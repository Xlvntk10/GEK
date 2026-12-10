import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import DefenseCard from './DefenseCard'
import ProtocolPage from './Protocol'
import QueuePage from './Queue'
import { storeSession, type AuthUser } from './auth-api'
import type { Defense, Protocol } from './gek-api'

// Данные вымышленные: сервер подменён fetch-заглушкой, которая отвечает по адресу запроса.
const members = ['Ахметова С. Б.', 'Жарасхан Н. Ж.', 'Мусайф М.', 'Қайупов Е. К.', 'Сұлтанғазиева А. Н.']
const scores = (values: (number | null)[]) => values.map((value, i) => ({ member_id: i + 1, position: i, member_name: members[i], title: i ? 'Член комиссии' : 'Председатель ГЭК', value }))
const defense = (patch: Partial<Defense> = {}): Defense => ({
  id: 7, group_id: 1, group_name: 'ИС-24 А-4', order_no: 3, student_name: 'Иванов Иван', assessment_type: 'project', assessment_name: 'Дипломный проект',
  topic: 'АРМ секретаря ГЭК', supervisor: 'Руководитель Р. Р.', reviewer: 'Рецензент Р. Р.', status: 'current', status_name: 'Защищается',
  scores: scores([5, 4, null, null, null]), scored: 2, members_total: 5, average: 4.5, suggested_grade: 5, suggested_grade_name: 'Отлично',
  final_grade: null, final_grade_name: null, confirmed_at: null, protocol_number: null, protocol_at: null, created_at: '2026-06-01T08:00:00', updated_at: '2026-06-01T08:00:00', ...patch,
})
const user = (role: AuthUser['role'], member_id: number | null = null): AuthUser => ({ id: 10, username: role, email: `${role}@gek.test`, name: 'Тест', role, member_id })
const reply = (body: unknown, status = 200, total?: number) => ({ ok: status < 400, status, json: async () => body, headers: new Headers(total === undefined ? {} : { 'X-Total-Count': String(total) }) })

function server(routes: Record<string, (init?: RequestInit) => ReturnType<typeof reply>>) {
  const fetch = vi.fn(async (url: string, init?: RequestInit) => {
    const key = Object.keys(routes).find(prefix => `${init?.method ?? 'GET'} ${url}`.startsWith(prefix))
    return key ? routes[key](init) : reply({ detail: 'нет маршрута' }, 404)
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

afterEach(() => { cleanup(); vi.unstubAllGlobals(); sessionStorage.clear(); localStorage.clear(); window.location.hash = '' })

test('член комиссии ставит оценку только в своей строке', async () => {
  storeSession({ token: 't', user: user('member', 3) })
  const fetch = server({
    'GET /api/defenses/7': () => reply(defense()),
    'PUT /api/defenses/7/score': () => reply(defense({ scores: scores([5, 4, 4, null, null]), scored: 3 })),
  })
  render(<DefenseCard id={7} />)
  const mine = await screen.findByRole('group', { name: 'Оценка: Мусайф М.' })
  const chair = screen.getByRole('group', { name: 'Оценка: Ахметова С. Б.' })
  expect(within(chair).getByRole('button', { name: '5' })).toBeDisabled()
  await userEvent.setup().click(within(mine).getByRole('button', { name: '4' }))
  const call = fetch.mock.calls.find(([, init]) => init?.method === 'PUT') as [string, RequestInit]
  expect(JSON.parse(call[1].body as string)).toEqual({ value: 4 })
  expect(await screen.findByText('Оценка 4 сохранена: Мусайф М.')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Подтвердить результат' })).not.toBeInTheDocument()
})

test('председатель подтверждает итог только когда все пять оценок выставлены', async () => {
  storeSession({ token: 't', user: user('chair', 1) })
  server({ 'GET /api/defenses/7': () => reply(defense()) })
  render(<DefenseCard id={7} />)
  expect(await screen.findByText(/станет доступно после всех 5 оценок \(сейчас 2\)/)).toBeInTheDocument()
  cleanup()
  const fetch = server({
    'GET /api/defenses/7': () => reply(defense({ scores: scores([5, 4, 4, 5, 4]), scored: 5, average: 4.4, suggested_grade: 4, suggested_grade_name: 'Хорошо' })),
    'POST /api/defenses/7/confirm': () => reply(defense({ status: 'done', final_grade: 4, final_grade_name: 'Хорошо', confirmed_at: '2026-06-01T09:00:00' })),
  })
  render(<DefenseCard id={7} />)
  const u = userEvent.setup()
  await u.selectOptions(await screen.findByLabelText('Итоговая оценка'), '4')
  expect(screen.getByRole('option', { name: '4 — Хорошо (по среднему)' })).toBeInTheDocument()
  await u.click(screen.getByRole('button', { name: 'Подтвердить результат' }))
  const call = fetch.mock.calls.find(([url]) => String(url).endsWith('/confirm')) as [string, RequestInit]
  expect(JSON.parse(call[1].body as string)).toEqual({ final_grade: 4 })
  expect(await screen.findByText(/Итог подтверждён .*«Хорошо»/)).toBeInTheDocument()
})

test('секретарь не видит кнопок оценок, но ведёт очередь', async () => {
  storeSession({ token: 't', user: user('secretary') })
  server({ 'GET /api/defenses/7': () => reply(defense()) })
  render(<DefenseCard id={7} />)
  expect(await screen.findByRole('button', { name: /Пропустить и дальше/ })).toBeInTheDocument()
  for (const button of within(screen.getByRole('group', { name: 'Оценка: Мусайф М.' })).getAllByRole('button')) expect(button).toBeDisabled()
})

test('очередь передаёт поиск и фильтры на сервер и показывает общее количество', async () => {
  storeSession({ token: 't', user: user('secretary') })
  const fetch = server({
    'GET /api/groups': () => reply([{ id: 1, name: 'ИС-24 А-4', specialty: '', created_at: '', total: 20, completed: 8, current_defense_id: 7 }]),
    'GET /api/defenses?': () => reply([defense()], 200, 1),
  })
  render(<QueuePage />)
  expect(await screen.findByText('Иванов Иван')).toBeInTheDocument()
  expect(screen.getByText('Найдено: 1. Нажмите на строку, чтобы открыть карточку и оценки.')).toBeInTheDocument()
  const u = userEvent.setup()
  await u.type(screen.getByPlaceholderText(/ФИО, тема/), 'Иванов')
  await u.selectOptions(screen.getByLabelText('Фильтр по состоянию'), 'current')
  await vi.waitFor(() => {
    const last = String(fetch.mock.calls.filter(([url]) => String(url).startsWith('/api/defenses?')).at(-1)?.[0])
    expect(last).toContain('group_id=1'); expect(last).toContain('status=current'); expect(last).toContain(`search=${encodeURIComponent('Иванов')}`)
  })
})

test('протокол до подтверждения помечен как черновик, после — с номером и решением', async () => {
  storeSession({ token: 't', user: user('secretary') })
  const base: Protocol = { draft: true, number: null, issued_at: null, session_date: '2026-06-15', commission_title: 'Государственная экзаменационная комиссия', group: 'ИС-24 А-4', student: 'Иванов Иван',
    assessment_type: 'project', assessment_name: 'Дипломный проект', topic_label: 'Тема проекта', topic: 'АРМ', supervisor: 'Р. Р.', reviewer: 'Р. Р.', scores: scores([5, 4, 4, 5, 4]), average: 4.4,
    final_grade: null, final_grade_name: null, final_grade_name_kz: null, decision: null, signatures: [{ role: 'Председатель ГЭК', name: 'Ахметова С. Б.' }, { role: 'Секретарь', name: 'Фамилия И. О.' }] }
  server({ 'GET /api/defenses/7/protocol': () => reply(base) })
  render(<ProtocolPage id={7} />)
  expect(await screen.findByRole('heading', { name: 'Протокол заседания ГЭК № —' })).toBeInTheDocument()
  expect(screen.getByText('по защите дипломного проекта · Черновик')).toBeInTheDocument()
  expect(screen.getByText('Ожидает подтверждения')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: /Печать черновика/ })).toBeInTheDocument()
  cleanup()
  server({ 'GET /api/defenses/7/protocol': () => reply({ ...base, draft: false, number: 12, final_grade: 4, final_grade_name: 'Хорошо', final_grade_name_kz: 'Жақсы', decision: 'Присвоить квалификацию' }) })
  render(<ProtocolPage id={7} />)
  expect(await screen.findByRole('heading', { name: 'Протокол заседания ГЭК № 12' })).toBeInTheDocument()
  expect(screen.getByText('Хорошо (4) · Жақсы')).toBeInTheDocument()
  expect(screen.getByText('5, 4, 4, 5, 4')).toBeInTheDocument()
  expect(screen.getAllByText('(қолы / подпись)')).toHaveLength(2)
  expect(screen.queryByText(/Черновик/)).not.toBeInTheDocument()
})
