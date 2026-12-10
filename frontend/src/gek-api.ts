import { useCallback, useEffect, useRef, useState } from 'react'
import { apiFetch, apiPage, errorText, type AuthUser, type Role } from './auth-api'

// Типы ответов API ГЭК (см. app/schemas.py) и общие помощники интерфейса.
export type Status = 'waiting' | 'current' | 'skipped' | 'done'
export type AssessmentType = 'project' | 'exam'
export type ScoreRow = { member_id: number; position: number; member_name: string; title: string; value: number | null }
export type Defense = {
  id: number; group_id: number; group_name: string; order_no: number; student_name: string
  assessment_type: AssessmentType; assessment_name: string; topic: string; supervisor: string; reviewer: string
  status: Status; status_name: string; scores: ScoreRow[]; scored: number; members_total: number
  average: number | null; suggested_grade: number | null; suggested_grade_name: string | null
  final_grade: number | null; final_grade_name: string | null; confirmed_at: string | null
  protocol_number: number | null; protocol_at: string | null; created_at: string; updated_at: string
}
export type Group = { id: number; name: string; specialty: string; created_at: string; total: number; completed: number; current_defense_id: number | null }
export type Member = { id: number; position: number; full_name: string; title: string; account_id: number | null; account_username: string | null }
export type Commission = { session_date: string; secretary_name: string; commission_title: string; members: Member[] }
export type Protocol = {
  draft: boolean; number: number | null; issued_at: string | null; session_date: string; commission_title: string
  group: string; student: string; assessment_type: AssessmentType; assessment_name: string; topic_label: string; topic: string
  supervisor: string | null; reviewer: string | null; scores: ScoreRow[]; average: number | null
  final_grade: number | null; final_grade_name: string | null; final_grade_name_kz: string | null
  decision: string | null; signatures: { role: string; name: string }[]
}
export type Statistics = {
  group: { id: number; name: string }; total: number; by_status: Record<Status, number>; by_type: Record<AssessmentType, number>
  completed: number; remaining: number; progress_percent: number; protocols: number; grades: Record<'5' | '4' | '3' | '2', number>
  average_final_grade: number | null; average_score: number | null; quality_percent: number | null; success_percent: number | null
  per_member: { member_id: number; position: number; full_name: string; scores: number; average: number | null }[]
  ledger: { id: number; order_no: number; student_name: string; assessment_name: string; topic: string; average: number | null; final_grade: number | null; final_grade_name: string | null; protocol_number: number | null; status: Status }[]
}
type Brief = Pick<Defense, 'id' | 'group_name' | 'student_name'>
export type Overview = {
  user: AuthUser; role_name: string; session_date: string; groups: number; total: number; completed: number; remaining: number
  skipped: number; progress_percent: number; protocols: number; average_final_grade: number | null
  current: (Brief & Pick<Defense, 'group_id' | 'assessment_name' | 'topic' | 'scored' | 'members_total' | 'average'>)[]
  awaiting_my_score: (Brief & { status: Status })[]
  ready_to_confirm: (Brief & { average: number | null; suggested_grade_name: string | null })[]
}

export const GRADES: { value: number; name: string }[] = [
  { value: 5, name: 'Отлично' }, { value: 4, name: 'Хорошо' }, { value: 3, name: 'Удовлетворительно' }, { value: 2, name: 'Неудовлетворительно' },
]
export const STATUS_NAMES: Record<Status, string> = { waiting: 'В очереди', current: 'Защищается', skipped: 'Пропущен', done: 'Завершён' }

// Права интерфейса повторяют серверную матрицу; сервер всё равно проверяет каждый запрос.
export const can = {
  edit: (role: Role) => role === 'admin' || role === 'secretary',
  queue: (role: Role) => role !== 'member',
  confirm: (role: Role) => role === 'admin' || role === 'chair',
  protocol: (role: Role) => role !== 'member',
  score: (role: Role) => role !== 'secretary',
}

export const formatDate = (value: string | null | undefined, withTime = false) => {
  if (!value) return '—'
  const parsed = /^\d{4}-\d{2}-\d{2}$/.test(value) ? new Date(`${value}T12:00:00`) : new Date(/[Z+]/.test(value.slice(10)) ? value : `${value}Z`)
  return parsed.toLocaleString('ru-RU', withTime
    ? { day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Almaty' }
    : { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Almaty' })
}
export const fmt = (value: number | null | undefined, digits = 2) => value === null || value === undefined ? '—' : value.toFixed(digits).replace('.', ',')

export const navigate = (route: string) => { window.location.hash = route }

const GROUP_KEY = 'gek-group'
/** Выбранная группа общая для очереди, статистики и управления и сохраняется в браузере. */
export function useSelectedGroup(groups: Group[]) {
  const [selected, setSelected] = useState<number | null>(() => Number(localStorage.getItem(GROUP_KEY)) || null)
  const valid = groups.some(g => g.id === selected) ? selected : groups[0]?.id ?? null
  const choose = (id: number) => { localStorage.setItem(GROUP_KEY, String(id)); setSelected(id) }
  return [valid, choose] as const
}

export function useGroups() {
  return useLoader(() => apiFetch<Group[]>('/groups'), [])
}

/** Загрузка данных с состоянием «загружается / ошибка» и необязательным автообновлением. */
export function useLoader<T>(load: () => Promise<T>, deps: unknown[], refreshMs = 0) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const loadRef = useRef(load)
  loadRef.current = load
  const reload = useCallback(async () => {
    try { setData(await loadRef.current()); setError('') }
    catch (e) { setError(errorText(e)) }
    finally { setLoading(false) }
  }, [])
  useEffect(() => {
    setLoading(true)
    void reload()
    if (!refreshMs) return
    // Оценки других членов комиссии появляются без перезагрузки страницы.
    const timer = window.setInterval(() => { if (!document.hidden) void reload() }, refreshMs)
    return () => window.clearInterval(timer)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  return { data, error, loading, reload, setData }
}

export { apiFetch, apiPage }
