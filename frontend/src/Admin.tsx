import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, ClipboardCheck, RefreshCw, Search, ShieldCheck, Trash2, UserPlus, Users } from 'lucide-react'
import { apiFetch, EMAIL, errorText, passwordProblem, ROLE_NAMES, roleName, USERNAME, useAuth, type Role } from './auth-api'
import { formatDate, type Commission, type Member } from './gek-api'

type AdminUser = { id: number; username: string; email: string; name: string; role: Role; role_name: string; member_id: number | null; member_name: string | null; is_active: boolean; created_at: string; last_login_at: string | null; scores_given: number }
type Stats = {
  users: { total: number; by_role: Record<Role, number>; active: number; blocked: number; unbound_members: number; logged_in_last_7_days: number; activity_percent: number }
  sessions: { active: number }
  defenses: { groups: number; total: number; completed: number; progress_percent: number; protocols: number; grades: Record<string, number>; quality_percent: number | null }
}
const ROLES = Object.keys(ROLE_NAMES) as Role[]

/** Подходящие места в составе: председатель — первая строка, член комиссии — строки 2–5. */
const placesFor = (role: Role, members: Member[]) => role === 'chair' ? members.filter(m => m.position === 0) : role === 'member' ? members.filter(m => m.position > 0) : []

function CreateUser({ members, onCreated }: { members: Member[]; onCreated: () => void }) {
  const empty = { username: '', email: '', name: '', password: '', role: 'member' as Role, member_id: '' }
  const [form, setForm] = useState(empty)
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)
  const places = placesFor(form.role, members)
  async function submit() {
    const problem = !form.name.trim() ? 'Введите фамилию и инициалы' : !USERNAME.test(form.username.trim().toLowerCase()) ? 'Логин: 3–32 символа, латиница и цифры' : !EMAIL.test(form.email.trim()) ? 'Неверный формат email' : form.role === 'chair' && !form.member_id ? 'Выберите место председателя' : passwordProblem(form.password)
    if (problem) { setStatus(problem); return }
    setBusy(true); setStatus('')
    try {
      await apiFetch('/admin/users', { body: { ...form, username: form.username.trim().toLowerCase(), email: form.email.trim(), member_id: form.member_id ? Number(form.member_id) : null } })
      setForm(empty); setStatus('Аккаунт создан'); onCreated()
    } catch (e) { setStatus(errorText(e)) } finally { setBusy(false) }
  }
  return <section className="panel settings-panel"><div className="section-heading"><h3><UserPlus size={18} /> Новый аккаунт</h3></div>
    <form className="admin-form" noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <label>Фамилия и инициалы<input maxLength={80} value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></label>
      <label>Логин<input maxLength={32} autoCapitalize="none" value={form.username} onChange={e => setForm({ ...form, username: e.target.value })} /></label>
      <label>Email<input type="email" maxLength={254} value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /></label>
      <label>Пароль<input type="password" autoComplete="new-password" maxLength={128} value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} /></label>
      <label>Роль<select value={form.role} onChange={e => setForm({ ...form, role: e.target.value as Role, member_id: '' })}>{ROLES.map(r => <option key={r} value={r}>{ROLE_NAMES[r]}</option>)}</select></label>
      {places.length > 0 && <label>Строка оценок<select value={form.member_id} onChange={e => setForm({ ...form, member_id: e.target.value })}><option value="">{form.role === 'member' ? 'Привязать позже' : 'Выберите…'}</option>{places.map(m => <option key={m.id} value={m.id} disabled={!!m.account_id}>{m.full_name}{m.account_id ? ' (занято)' : ''}</option>)}</select></label>}
      <button className="primary compact" disabled={busy}>{busy ? 'Создаём…' : 'Создать'}<ArrowRight size={16} /></button>
    </form>{status && <p className="small-note" role="status">{status}</p>}</section>
}

/** Панель администратора: статистика системы и управление аккаунтами с привязкой к составу ГЭК. */
export default function AdminPanel() {
  const session = useAuth()
  const [stats, setStats] = useState<Stats | null>(null)
  const [users, setUsers] = useState<AdminUser[]>([])
  const [members, setMembers] = useState<Member[]>([])
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const isAdmin = session?.user.role === 'admin'
  const load = useCallback(async () => {
    if (!isAdmin) return
    try {
      const params = new URLSearchParams()
      if (search.trim()) params.set('search', search.trim())
      if (role) params.set('role', role)
      const [s, list, commission] = await Promise.all([apiFetch<Stats>('/admin/stats'), apiFetch<AdminUser[]>(`/admin/users?${params}`), apiFetch<Commission>('/commission')])
      setStats(s); setUsers(list); setMembers(commission.members); setError('')
    } catch (e) { setError(errorText(e)) }
  }, [isAdmin, search, role])
  useEffect(() => { void load() }, [load])
  if (!session) return null
  if (!isAdmin) return <section className="panel settings-panel auth-panel" role="alert"><h2>Доступ запрещён</h2><p className="small-note">Панель доступна только роли «Администратор». Ваша роль: {roleName(session.user.role)}.</p></section>
  async function change(user: AdminUser, body: Record<string, unknown>, done: string) {
    try { await apiFetch(`/admin/users/${user.id}`, { method: 'PATCH', body }); setNotice(done); void load() } catch (e) { setNotice(errorText(e)) }
  }
  async function remove(user: AdminUser) {
    if (!window.confirm(`Удалить аккаунт «${user.username}»? Выставленные оценки останутся в базе. Действие нельзя отменить.`)) return
    try { await apiFetch(`/admin/users/${user.id}`, { method: 'DELETE' }); setNotice(`Аккаунт «${user.username}» удалён`); void load() } catch (e) { setNotice(errorText(e)) }
  }
  function changeRole(user: AdminUser, next: Role) {
    const places = placesFor(next, members).filter(m => !m.account_id || m.account_id === user.id)
    if (next === 'chair' && !places.length) { setNotice('Место председателя уже занято другим аккаунтом'); return }
    void change(user, next === 'chair' ? { role: next, member_id: places[0].id } : { role: next }, `Роль изменена: ${ROLE_NAMES[next]}. Сеансы пользователя завершены.`)
  }
  return <>
    <div className="page-intro"><p>Панель администратора</p><h2>Аккаунты и состояние системы</h2><span>Все показатели считаются запросами к базе данных в момент открытия.</span></div>
    {error && <div className="error-box" role="alert">{error}<button className="text-button" onClick={load}><RefreshCw size={16} />Повторить</button></div>}
    {stats && <><div className="analytics-stats">
      <div className="stat-card"><span className="stat-icon lilac"><Users size={20} /></span><strong>{stats.users.total}</strong><span>Аккаунтов · членов комиссии {stats.users.by_role.member}</span></div>
      <div className="stat-card"><span className="stat-icon yellow"><ShieldCheck size={20} /></span><strong>{stats.users.unbound_members}</strong><span>Без привязки к строке оценок</span></div>
      <div className="stat-card"><span className="stat-icon lilac"><ClipboardCheck size={20} /></span><strong>{stats.defenses.progress_percent}<small>%</small></strong><span>Завершено {stats.defenses.completed} из {stats.defenses.total} · групп {stats.defenses.groups}</span></div>
      <div className="stat-card"><span className="stat-icon yellow"><ShieldCheck size={20} /></span><strong>{stats.sessions.active}</strong><span>Активных сеансов · заблокировано {stats.users.blocked}</span></div></div>
      <p className="small-note">По ролям: {ROLES.map(r => `${ROLE_NAMES[r]} — ${stats.users.by_role[r]}`).join(', ')}. Протоколов: {stats.defenses.protocols}. Качество знаний: {stats.defenses.quality_percent === null ? '—' : String(stats.defenses.quality_percent).replace('.', ',')} %.</p></>}
    <div className="section-heading"><h2>Аккаунты</h2><button className="text-button" onClick={load}><RefreshCw size={16} />Обновить</button></div>
    <div className="catalogue-toolbar"><label className="search-input"><Search size={17} /><span className="sr-only">Поиск</span><input placeholder="Поиск по логину, имени или email" maxLength={80} value={search} onChange={e => setSearch(e.target.value)} /></label>
      <select aria-label="Фильтр по роли" value={role} onChange={e => setRole(e.target.value)}><option value="">Все роли</option>{ROLES.map(r => <option key={r} value={r}>{ROLE_NAMES[r]}</option>)}</select></div>
    {notice && <p className="small-note" role="status">{notice}</p>}
    <div className="table-scroll"><table className="practice-table admin-table"><thead><tr><th>Пользователь</th><th>Роль</th><th>Строка оценок</th><th>Статус</th><th>Оценок</th><th>Вход</th><th /></tr></thead>
      <tbody>{users.map(u => { const self = u.id === session.user.id; const places = placesFor(u.role, members); return <tr key={u.id}><td><strong>{u.name}</strong><br /><small className="small-note">{u.username} · {u.email}</small></td>
        <td><select aria-label={`Роль ${u.username}`} value={u.role} disabled={self} onChange={e => changeRole(u, e.target.value as Role)}>{ROLES.map(r => <option key={r} value={r}>{ROLE_NAMES[r]}</option>)}</select></td>
        <td>{places.length ? <select aria-label={`Строка оценок ${u.username}`} value={u.member_id ?? ''} onChange={e => e.target.value && change(u, { member_id: Number(e.target.value) }, 'Аккаунт привязан к члену комиссии')}>
          {u.member_id === null && <option value="">не привязан</option>}{places.map(m => <option key={m.id} value={m.id} disabled={!!m.account_id && m.account_id !== u.id}>{m.full_name}</option>)}</select> : '—'}</td>
        <td>{u.is_active ? 'Активен' : 'Заблокирован'}</td><td>{u.scores_given}</td><td><small>{formatDate(u.last_login_at, true)}</small></td>
        <td><div className="button-row admin-actions"><button className="secondary compact" disabled={self} onClick={() => change(u, { is_active: !u.is_active }, u.is_active ? 'Аккаунт заблокирован' : 'Аккаунт разблокирован')}>{u.is_active ? 'Заблокировать' : 'Разблокировать'}</button>
          <button className="text-button" disabled={self} aria-label={`Удалить ${u.username}`} onClick={() => remove(u)}><Trash2 size={16} /></button></div></td></tr> })}</tbody></table></div>
    {!users.length && <p className="small-note">Никого не найдено.</p>}
    <CreateUser members={members} onCreated={load} />
  </>
}
