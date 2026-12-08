import { useEffect, useState } from 'react'
import { ArrowRight, Eye, EyeOff, LogOut, ShieldCheck, UserRound } from 'lucide-react'
import { authFetch, EMAIL, passwordProblem, signIn, signOut, signUp, USERNAME, useAuth } from './auth-api'

const go = (route: string) => { window.location.hash = route }

function PasswordField({ label, value, onChange, autoComplete }: { label: string; value: string; onChange: (v: string) => void; autoComplete: string }) {
  const [visible, setVisible] = useState(false)
  return <label>{label}<span className="password-field"><input type={visible ? 'text' : 'password'} required maxLength={128} autoComplete={autoComplete} value={value} onChange={e => onChange(e.target.value)} />
    <button type="button" className="text-button" aria-label={visible ? 'Скрыть пароль' : 'Показать пароль'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={17} /> : <Eye size={17} />}</button></span></label>
}

export function LoginPage() {
  const session = useAuth()
  const [login, setLogin] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (session) return <AlreadySigned name={session.user.name} />
  async function submit() {
    if (!login.trim() || !password) { setError('Введите логин и пароль'); return }
    setBusy(true); setError('')
    try {
      const user = await signIn(login, password)
      go(user.role === 'admin' ? 'admin' : 'me')
    } catch (e) { setError(e instanceof Error ? e.message : 'Не удалось войти') }
    finally { setBusy(false) }
  }
  return <section className="panel settings-panel auth-panel"><span className="eyebrow green">ВХОД В АККАУНТ</span><h2>Войти по логину</h2>
    <p className="small-note">Используй логин или email и пароль. После входа администратор попадает в панель администратора.</p>
    <form noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <label>Логин или email<input required autoFocus autoComplete="username" autoCapitalize="none" spellCheck={false} maxLength={254} value={login} onChange={e => setLogin(e.target.value)} /></label>
      <PasswordField label="Пароль" autoComplete="current-password" value={password} onChange={setPassword} />
      {error && <div className="error-box" role="alert">{error}</div>}
      <button className="primary" disabled={busy}>{busy ? 'Проверяем…' : 'Войти'}<ArrowRight size={17} /></button>
    </form>
    <div className="button-row"><span className="small-note">Нет аккаунта?</span><a className="text-button" href="#register">Зарегистрироваться</a></div>
  </section>
}

export function RegisterPage() {
  const session = useAuth()
  const [form, setForm] = useState({ username: '', email: '', name: '', password: '', confirm: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  if (session) return <AlreadySigned name={session.user.name} />
  const set = (key: keyof typeof form) => (value: string) => setForm(current => ({ ...current, [key]: value }))
  function problem() {
    if (!form.name.trim()) return 'Введите имя'
    if (!USERNAME.test(form.username.trim().toLowerCase())) return 'Логин: 3–32 символа — латиница, цифры, точка, дефис или подчёркивание'
    if (!EMAIL.test(form.email.trim())) return 'Неверный формат email'
    return passwordProblem(form.password) || (form.password !== form.confirm ? 'Пароли не совпадают' : '')
  }
  async function submit() {
    const found = problem()
    if (found) { setError(found); return }
    setBusy(true); setError('')
    try { await signUp({ username: form.username.toLowerCase(), email: form.email, name: form.name, password: form.password }); go('me') }
    catch (e) { setError(e instanceof Error ? e.message : 'Не удалось зарегистрироваться') }
    finally { setBusy(false) }
  }
  return <section className="panel settings-panel auth-panel"><span className="eyebrow green">НОВЫЙ АККАУНТ</span><h2>Регистрация</h2>
    <p className="small-note">Новый аккаунт получает роль «Пользователь». Роль администратора назначает только администратор.</p>
    <form noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <label>Имя и фамилия<input required autoFocus maxLength={80} autoComplete="name" value={form.name} onChange={e => set('name')(e.target.value)} /></label>
      <label>Логин<input required maxLength={32} autoComplete="username" autoCapitalize="none" spellCheck={false} value={form.username} onChange={e => set('username')(e.target.value)} /></label>
      <label>Email<input type="email" required maxLength={254} autoComplete="email" autoCapitalize="none" spellCheck={false} value={form.email} onChange={e => set('email')(e.target.value)} /></label>
      <PasswordField label="Пароль (от 8 символов, буквы и цифры)" autoComplete="new-password" value={form.password} onChange={set('password')} />
      <PasswordField label="Повторите пароль" autoComplete="new-password" value={form.confirm} onChange={set('confirm')} />
      {error && <div className="error-box" role="alert">{error}</div>}
      <button className="primary" disabled={busy}>{busy ? 'Создаём…' : 'Создать аккаунт'}<ArrowRight size={17} /></button>
    </form>
    <div className="button-row"><span className="small-note">Уже есть аккаунт?</span><a className="text-button" href="#login">Войти</a></div>
  </section>
}

function AlreadySigned({ name }: { name: string }) {
  return <section className="panel settings-panel auth-panel"><h2>Вы уже вошли как {name}</h2><div className="button-row"><a className="primary" href="#me">Мой аккаунт<ArrowRight size={16} /></a></div></section>
}

type WordStats = { total: number; learned: number; remaining: number; learned_percent: number; average_difficulty: number | null; by_skill: { skill: string; total: number; learned: number; learned_percent: number | null }[] }
const skillNames: Record<string, string> = { listening: 'Listening', reading: 'Reading', writing: 'Writing', speaking: 'Speaking' }
export const roleName = (role: string) => role === 'admin' ? 'Администратор' : 'Пользователь'

export function ProfilePage() {
  const session = useAuth()
  const [stats, setStats] = useState<WordStats | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!session) return
    authFetch<WordStats>('/words/stats').then(setStats).catch(e => setError(e instanceof Error ? e.message : 'Ошибка'))
  }, [session])
  if (!session) return <section className="panel settings-panel auth-panel"><h2>Вы не вошли в аккаунт</h2><p className="small-note">Войдите, чтобы увидеть свой профиль и прогресс словаря.</p><div className="button-row"><a className="primary" href="#login">Войти<ArrowRight size={16} /></a><a className="text-button" href="#register">Регистрация</a></div></section>
  const { user } = session
  return <>
    <section className="panel settings-panel account-card"><div className="section-heading"><h3><UserRound size={19} /> {user.name}</h3><span className="tag">{roleName(user.role)}</span></div>
      <div className="metadata"><span>Логин: {user.username ?? '—'}</span><span>Email: {user.email}</span></div>
      <div className="button-row">{user.role === 'admin' && <a className="primary compact" href="#admin"><ShieldCheck size={16} />Панель администратора</a>}
        <button className="secondary compact" onClick={async () => { await signOut(); go('login') }}><LogOut size={16} />Выйти из аккаунта</button></div></section>
    <div className="section-heading"><h2>Мой словарь: расчёт прогресса</h2><span className="small-note">по данным базы, обновляется при открытии</span></div>
    {error && <div className="error-box" role="alert">{error}</div>}
    {stats && <><div className="analytics-stats">
      <div className="stat-card"><strong>{stats.learned_percent}<small>%</small></strong><span>Изучено слов</span></div>
      <div className="stat-card"><strong>{stats.learned}</strong><span>Изучено из {stats.total}</span></div>
      <div className="stat-card"><strong>{stats.remaining}</strong><span>Осталось изучить</span></div>
      <div className="stat-card"><strong>{stats.average_difficulty ?? '—'}</strong><span>Средняя сложность (1–5)</span></div></div>
      <div className="level-strip"><span>Прогресс</span><div className="progress-track" role="progressbar" aria-label="Изучено слов" aria-valuenow={stats.learned_percent} aria-valuemin={0} aria-valuemax={100}><span style={{ width: `${stats.learned_percent}%` }} /></div><span>{stats.learned} / {stats.total}</span></div>
      <section className="panel"><h3>По навыкам IELTS</h3><div className="table-scroll"><table className="practice-table"><thead><tr><th>Навык</th><th>Слов</th><th>Изучено</th><th>Процент</th></tr></thead><tbody>{stats.by_skill.map(row => <tr key={row.skill}><td>{skillNames[row.skill] ?? row.skill}</td><td>{row.total}</td><td>{row.learned}</td><td>{row.learned_percent === null ? '—' : `${row.learned_percent}%`}</td></tr>)}</tbody></table></div>
        <p className="small-note">Процент изученных = изученные / все слова × 100. Слова добавляются в мобильном приложении.</p></section></>}
  </>
}
