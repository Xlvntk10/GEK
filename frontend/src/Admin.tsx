import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, RefreshCw, Search, ShieldCheck, Trash2, UserPlus, Users } from 'lucide-react'
import { authFetch, EMAIL, passwordProblem, USERNAME, useAuth, type Role } from './auth-api'
import { roleName } from './Auth'

type AdminUser = { id: number; username: string | null; email: string; name: string; role: Role; is_active: boolean; created_at: string; last_login_at: string | null; words: number; learned: number; learned_percent: number }
type Stats = {
  users: { total: number; admins: number; regular: number; active: number; blocked: number; new_last_7_days: number; logged_in_last_7_days: number; activity_percent: number }
  sessions: { active: number }
  words: { total: number; learned: number; remaining: number; learned_percent: number; per_user: number; by_skill: { skill: string; total: number; learned: number; learned_percent: number | null }[] }
  registrations: { date: string; count: number }[]
  top_users: { id: number; username: string | null; name: string; words: number; learned: number; learned_percent: number }[]
}
const date = (value: string | null) => value ? new Date(value.endsWith('Z') || value.includes('+') ? value : value + 'Z').toLocaleString('ru-RU', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Almaty' }) : '—'
const text = (e: unknown) => e instanceof Error ? e.message : 'Ошибка запроса'

function RegistrationChart({ days }: { days: Stats['registrations'] }) {
  const max = Math.max(1, ...days.map(d => d.count))
  return <svg className="activity-chart" viewBox="0 0 560 150" role="img" aria-label={`Регистрации за 14 дней: ${days.map(d => `${d.date} — ${d.count}`).join('; ')}`}>
    <line x1="10" y1="118" x2="550" y2="118" stroke="var(--border)" />
    {days.map((day, i) => { const h = day.count / max * 85; return <g key={day.date}><rect x={16 + i * 38.5} y={118 - h} width="24" height={h} rx="4" fill="var(--green)" opacity=".8" /><text x={28 + i * 38.5} y={Math.max(14, 110 - h)} textAnchor="middle" fill="var(--text)" fontSize="11">{day.count}</text><text x={28 + i * 38.5} y="138" textAnchor="middle" fill="var(--muted)" fontSize="9">{day.date.slice(8)}.{day.date.slice(5, 7)}</text></g> })}
  </svg>
}

function CreateUser({ onCreated }: { onCreated: () => void }) {
  const empty = { username: '', email: '', name: '', password: '', role: 'user' as Role }
  const [form, setForm] = useState(empty)
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit() {
    const problem = !form.name.trim() ? 'Введите имя' : !USERNAME.test(form.username.trim().toLowerCase()) ? 'Логин: 3–32 символа, латиница и цифры' : !EMAIL.test(form.email.trim()) ? 'Неверный формат email' : passwordProblem(form.password)
    if (problem) { setStatus(problem); return }
    setBusy(true); setStatus('')
    try { await authFetch('/admin/users', { body: { ...form, username: form.username.trim().toLowerCase(), email: form.email.trim() } }); setForm(empty); setStatus('Пользователь создан'); onCreated() }
    catch (e) { setStatus(text(e)) } finally { setBusy(false) }
  }
  return <section className="panel settings-panel"><div className="section-heading"><h3><UserPlus size={18} /> Новый пользователь</h3></div>
    <form className="admin-form" noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <label>Имя и фамилия<input maxLength={80} value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></label>
      <label>Логин<input maxLength={32} autoCapitalize="none" value={form.username} onChange={e => setForm({ ...form, username: e.target.value })} /></label>
      <label>Email<input type="email" maxLength={254} value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} /></label>
      <label>Пароль<input type="password" autoComplete="new-password" maxLength={128} value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} /></label>
      <label>Роль<select value={form.role} onChange={e => setForm({ ...form, role: e.target.value as Role })}><option value="user">Пользователь</option><option value="admin">Администратор</option></select></label>
      <button className="primary compact" disabled={busy}>{busy ? 'Создаём…' : 'Создать'}<ArrowRight size={16} /></button>
    </form>{status && <p className="small-note" role="status">{status}</p>}</section>
}

export default function AdminPanel() {
  const session = useAuth()
  const [stats, setStats] = useState<Stats | null>(null)
  const [users, setUsers] = useState<AdminUser[]>([])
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
      const [s, list] = await Promise.all([authFetch<Stats>('/admin/stats'), authFetch<AdminUser[]>(`/admin/users?${params}`)])
      setStats(s); setUsers(list); setError('')
    } catch (e) { setError(text(e)) }
  }, [isAdmin, search, role])
  useEffect(() => { void load() }, [load])
  if (!session) return <section className="panel settings-panel auth-panel"><h2>Панель администратора</h2><p className="small-note">Войдите под учётной записью администратора.</p><div className="button-row"><a className="primary" href="#login">Войти<ArrowRight size={16} /></a></div></section>
  if (!isAdmin) return <section className="panel settings-panel auth-panel" role="alert"><h2>Доступ запрещён</h2><p className="small-note">Панель доступна только роли «Администратор». Ваша роль: {roleName(session.user.role)}.</p><div className="button-row"><a className="primary" href="#me">Мой аккаунт<ArrowRight size={16} /></a></div></section>
  async function change(user: AdminUser, body: Partial<Pick<AdminUser, 'role' | 'is_active'>>, done: string) {
    try { await authFetch(`/admin/users/${user.id}`, { method: 'PATCH', body }); setNotice(done); void load() } catch (e) { setNotice(text(e)) }
  }
  async function remove(user: AdminUser) {
    if (!window.confirm(`Удалить пользователя «${user.username ?? user.email}» вместе с его словами? Действие нельзя отменить.`)) return
    try { await authFetch(`/admin/users/${user.id}`, { method: 'DELETE' }); setNotice(`Пользователь «${user.username ?? user.email}» удалён`); void load() } catch (e) { setNotice(text(e)) }
  }
  return <>
    <div className="page-intro"><p>Панель администратора</p><h2>Пользователи и статистика системы</h2><span>Все показатели считаются запросами к базе данных в момент открытия.</span></div>
    {error && <div className="error-box" role="alert">{error}<button className="text-button" onClick={load}><RefreshCw size={16} />Повторить</button></div>}
    {stats && <><div className="analytics-stats">
      <div className="stat-card"><span className="stat-icon lilac"><Users size={20} /></span><strong>{stats.users.total}</strong><span>Пользователей · админов {stats.users.admins}</span></div>
      <div className="stat-card"><span className="stat-icon green-bg"><ShieldCheck size={20} /></span><strong>{stats.users.activity_percent}<small>%</small></strong><span>Входили за 7 дней ({stats.users.logged_in_last_7_days})</span></div>
      <div className="stat-card"><span className="stat-icon yellow"><UserPlus size={20} /></span><strong>{stats.users.new_last_7_days}</strong><span>Новых за 7 дней · заблокировано {stats.users.blocked}</span></div>
      <div className="stat-card"><span className="stat-icon lilac"><ShieldCheck size={20} /></span><strong>{stats.sessions.active}</strong><span>Активных сессий</span></div></div>
      <div className="level-strip"><span>Слова всех пользователей</span><div className="progress-track" role="progressbar" aria-label="Изучено слов всеми пользователями" aria-valuenow={stats.words.learned_percent} aria-valuemin={0} aria-valuemax={100}><span style={{ width: `${stats.words.learned_percent}%` }} /></div><span>{stats.words.learned} из {stats.words.total} изучено ({stats.words.learned_percent}%) · в среднем {stats.words.per_user} на пользователя</span></div>
      <div className="analytics-columns"><section className="panel"><h3>Регистрации за 14 дней</h3><RegistrationChart days={stats.registrations} /></section>
        <section className="panel"><h3>Самые активные</h3>{stats.top_users.length ? <div className="table-scroll"><table className="practice-table"><thead><tr><th>Пользователь</th><th>Слов</th><th>Изучено</th></tr></thead><tbody>{stats.top_users.map(u => <tr key={u.id}><td>{u.name}<br /><small className="small-note">{u.username}</small></td><td>{u.words}</td><td>{u.learned} ({u.learned_percent}%)</td></tr>)}</tbody></table></div> : <p className="small-note">Пока нет пользователей.</p>}</section></div></>}
    <div className="section-heading"><h2>Управление пользователями</h2><button className="text-button" onClick={load}><RefreshCw size={16} />Обновить</button></div>
    <div className="catalogue-toolbar"><label className="search-input"><Search size={17} /><span className="sr-only">Поиск</span><input placeholder="Поиск по логину, имени или email" maxLength={80} value={search} onChange={e => setSearch(e.target.value)} /></label>
      <select aria-label="Фильтр по роли" value={role} onChange={e => setRole(e.target.value)}><option value="">Все роли</option><option value="admin">Администраторы</option><option value="user">Пользователи</option></select></div>
    {notice && <p className="small-note" role="status">{notice}</p>}
    <div className="table-scroll"><table className="practice-table admin-table"><thead><tr><th>ID</th><th>Пользователь</th><th>Роль</th><th>Статус</th><th>Слова</th><th>Регистрация / вход</th><th>Действия</th></tr></thead>
      <tbody>{users.map(u => { const self = u.id === session.user.id; return <tr key={u.id}><td>{u.id}</td><td><strong>{u.name}</strong><br /><small className="small-note">{u.username ?? '—'} · {u.email}</small></td>
        <td><select aria-label={`Роль ${u.username ?? u.email}`} value={u.role} disabled={self} onChange={e => change(u, { role: e.target.value as Role }, `Роль изменена: ${roleName(e.target.value)}`)}><option value="user">Пользователь</option><option value="admin">Администратор</option></select></td>
        <td>{u.is_active ? 'Активен' : 'Заблокирован'}</td><td>{u.learned} / {u.words} ({u.learned_percent}%)</td><td><small>{date(u.created_at)}<br />{date(u.last_login_at)}</small></td>
        <td><div className="button-row admin-actions"><button className="secondary compact" disabled={self} onClick={() => change(u, { is_active: !u.is_active }, u.is_active ? 'Пользователь заблокирован' : 'Пользователь разблокирован')}>{u.is_active ? 'Заблокировать' : 'Разблокировать'}</button>
          <button className="text-button" disabled={self} aria-label={`Удалить ${u.username ?? u.email}`} onClick={() => remove(u)}><Trash2 size={16} /></button></div></td></tr> })}</tbody></table></div>
    {!users.length && <p className="small-note">Никого не найдено.</p>}
    <CreateUser onCreated={load} />
  </>
}
