import { useState } from 'react'
import { ArrowRight, Eye, EyeOff, KeyRound, LogOut, ShieldCheck, UserRound } from 'lucide-react'
import { apiFetch, EMAIL, errorText, passwordProblem, refreshMe, roleName, signIn, signOut, signUp, USERNAME, useAuth, type AuthUser } from './auth-api'
import { navigate } from './gek-api'

export function PasswordField({ label, value, onChange, autoComplete }: { label: string; value: string; onChange: (v: string) => void; autoComplete: string }) {
  const [visible, setVisible] = useState(false)
  return <label>{label}<span className="password-field"><input type={visible ? 'text' : 'password'} required maxLength={128} autoComplete={autoComplete} value={value} onChange={e => onChange(e.target.value)} />
    <button type="button" className="text-button" aria-label={visible ? 'Скрыть пароль' : 'Показать пароль'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff size={17} /> : <Eye size={17} />}</button></span></label>
}

export function LoginPage() {
  const [login, setLogin] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit() {
    if (!login.trim() || !password) { setError('Введите логин и пароль'); return }
    setBusy(true); setError('')
    try {
      const user = await signIn(login, password)
      navigate(user.role === 'admin' ? 'admin' : 'session')
    } catch (e) { setError(errorText(e)) }
    finally { setBusy(false) }
  }
  return <section className="panel settings-panel auth-panel"><span className="eyebrow green">ВХОД В АРМ ГЭК</span><h2>Войти по логину</h2>
    <p className="small-note">Используйте логин или email и пароль, выданные администратором. Права зависят от роли: администратор, председатель ГЭК, секретарь или член комиссии.</p>
    <form noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <label>Логин или email<input required autoFocus autoComplete="username" autoCapitalize="none" spellCheck={false} maxLength={254} value={login} onChange={e => setLogin(e.target.value)} /></label>
      <PasswordField label="Пароль" autoComplete="current-password" value={password} onChange={setPassword} />
      {error && <div className="error-box" role="alert">{error}</div>}
      <button className="primary" disabled={busy}>{busy ? 'Проверяем…' : 'Войти'}<ArrowRight size={17} /></button>
    </form>
    <div className="button-row"><span className="small-note">Член комиссии без аккаунта?</span><a className="text-button" href="#register">Зарегистрироваться</a></div>
  </section>
}

export function RegisterPage() {
  const [form, setForm] = useState({ username: '', email: '', name: '', password: '', confirm: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (key: keyof typeof form) => (value: string) => setForm(current => ({ ...current, [key]: value }))
  function problem() {
    if (!form.name.trim()) return 'Введите фамилию и инициалы'
    if (!USERNAME.test(form.username.trim().toLowerCase())) return 'Логин: 3–32 символа — латиница, цифры, точка, дефис или подчёркивание'
    if (!EMAIL.test(form.email.trim())) return 'Неверный формат email'
    return passwordProblem(form.password) || (form.password !== form.confirm ? 'Пароли не совпадают' : '')
  }
  async function submit() {
    const found = problem()
    if (found) { setError(found); return }
    setBusy(true); setError('')
    try { await signUp({ username: form.username.toLowerCase(), email: form.email, name: form.name, password: form.password }); navigate('me') }
    catch (e) { setError(errorText(e)) }
    finally { setBusy(false) }
  }
  return <section className="panel settings-panel auth-panel"><span className="eyebrow green">НОВЫЙ АККАУНТ</span><h2>Регистрация члена комиссии</h2>
    <p className="small-note">Новый аккаунт получает роль «Член комиссии» без привязки к строке оценок. Выставлять оценки можно после того, как администратор свяжет аккаунт с вашим местом в составе ГЭК.</p>
    <form noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <label>Фамилия и инициалы<input required autoFocus maxLength={80} autoComplete="name" value={form.name} onChange={e => set('name')(e.target.value)} /></label>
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

function ChangePassword() {
  const [form, setForm] = useState({ current: '', next: '', confirm: '' })
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit() {
    const problem = !form.current ? 'Введите текущий пароль' : passwordProblem(form.next) || (form.next !== form.confirm ? 'Пароли не совпадают' : '')
    if (problem) { setStatus(problem); return }
    setBusy(true)
    try {
      await apiFetch<AuthUser>('/auth/me', { method: 'PATCH', body: { current_password: form.current, new_password: form.next } })
      setForm({ current: '', next: '', confirm: '' }); setStatus('Пароль изменён. Остальные сеансы завершены.')
    } catch (e) { setStatus(errorText(e)) } finally { setBusy(false) }
  }
  return <section className="panel settings-panel"><h3><KeyRound size={18} /> Смена пароля</h3>
    <form className="admin-form" noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <PasswordField label="Текущий пароль" autoComplete="current-password" value={form.current} onChange={v => setForm({ ...form, current: v })} />
      <PasswordField label="Новый пароль" autoComplete="new-password" value={form.next} onChange={v => setForm({ ...form, next: v })} />
      <PasswordField label="Повторите новый" autoComplete="new-password" value={form.confirm} onChange={v => setForm({ ...form, confirm: v })} />
      <button className="primary compact" disabled={busy}>{busy ? 'Сохраняем…' : 'Сменить пароль'}</button>
    </form>{status && <p className="small-note" role="status">{status}</p>}</section>
}

export function ProfilePage() {
  const session = useAuth()
  if (!session) return null
  const { user } = session
  const rights: Record<string, string[]> = {
    admin: ['управляет аккаунтами и составом комиссии', 'создаёт группы и аттестации', 'исправляет любую оценку до подтверждения', 'может снять подтверждённый итог'],
    chair: ['ставит свою оценку (первая строка комиссии)', 'фиксирует итоговую оценку после всех пяти оценок', 'ведёт очередь и формирует протоколы'],
    secretary: ['создаёт группы и карточки аттестаций', 'ведёт очередь защит', 'формирует и печатает протоколы', 'не выставляет оценки'],
    member: ['ставит оценку только в своей строке', 'оценивает текущую или пропущенную защиту', 'не меняет чужие оценки и подтверждённый итог'],
  }
  return <>
    <section className="panel settings-panel account-card"><div className="section-heading"><h3><UserRound size={19} /> {user.name}</h3><span className="tag">{roleName(user.role)}</span></div>
      <div className="metadata"><span>Логин: {user.username}</span><span>Email: {user.email}</span></div>
      {user.role === 'member' && !user.member_id && <p className="notice-box" role="status">Аккаунт ещё не связан с членом комиссии. Администратор привяжет его в разделе «Админ-панель», после чего появится ваша строка оценок.</p>}
      <h4>Что может ваша роль</h4><ul className="rights-list">{rights[user.role].map(item => <li key={item}>{item}</li>)}</ul>
      <div className="button-row">{user.role === 'admin' && <a className="primary compact" href="#admin"><ShieldCheck size={16} />Панель администратора</a>}
        <button className="secondary compact" onClick={() => void refreshMe()}>Обновить права</button>
        <button className="secondary compact" onClick={async () => { await signOut(); navigate('login') }}><LogOut size={16} />Выйти</button></div></section>
    <ChangePassword />
  </>
}
