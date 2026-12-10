import { useEffect, useState } from 'react'
import { BarChart3, ChevronRight, ClipboardList, FolderCog, Gavel, Landmark, LogIn, Moon, ShieldCheck, Sun, UserPlus, UserRound } from 'lucide-react'
import { AuthorSignature } from './About'
import { LoginPage, ProfilePage, RegisterPage } from './Auth'
import AdminPanel from './Admin'
import DefenseCard from './DefenseCard'
import ManagePage from './Manage'
import ProtocolPage from './Protocol'
import QueuePage from './Queue'
import SessionPage from './Session'
import StatsPage from './Stats'
import { roleName, useAuth, type Role } from './auth-api'
import { can } from './gek-api'

export const readRoute = () => window.location.hash.slice(1).replace(/^\/+|\/+$/g, '') || 'session'

type NavItem = { id: string; label: string; icon: typeof Gavel; visible: (role: Role) => boolean }
const NAV: NavItem[] = [
  { id: 'session', label: 'Заседание', icon: Gavel, visible: () => true },
  { id: 'queue', label: 'Очередь защит', icon: ClipboardList, visible: () => true },
  { id: 'stats', label: 'Статистика', icon: BarChart3, visible: () => true },
  { id: 'manage', label: 'Управление', icon: FolderCog, visible: can.edit },
  { id: 'admin', label: 'Админ-панель', icon: ShieldCheck, visible: role => role === 'admin' },
  { id: 'me', label: 'Профиль', icon: UserRound, visible: () => true },
]
const TITLES: Record<string, [string, string]> = {
  session: ['Заседание', 'Ход заседания ГЭК'], queue: ['Очередь защит', 'Очередь защит'], stats: ['Статистика', 'Статистика группы'],
  manage: ['Управление', 'Группы, записи, комиссия'], admin: ['Админ-панель', 'Управление системой'], me: ['Профиль', 'Мой профиль'],
  defense: ['Аттестация', 'Карточка аттестации'], protocol: ['Протокол', 'Протокол заседания'],
  login: ['Вход', 'АРМ секретаря ГЭК'], register: ['Регистрация', 'Новый аккаунт'],
}

function useRoute() {
  const [route, setRoute] = useState(readRoute)
  useEffect(() => {
    const update = () => { setRoute(readRoute()); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  return route
}

function useTheme() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light')
  const toggle = () => {
    const next = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    try { localStorage.setItem('gek-theme', next) } catch { /* тема действует до перезагрузки */ }
    setTheme(next)
  }
  return [theme, toggle] as const
}

function Page({ route, role }: { route: string; role: Role }) {
  const [section, param] = route.split('/')
  const id = Number(param)
  if (section === 'defense' && id > 0) return <DefenseCard key={id} id={id} />
  if (section === 'protocol' && id > 0) return <ProtocolPage key={id} id={id} />
  switch (section) {
    case 'queue': return <QueuePage />
    case 'stats': return <StatsPage />
    case 'manage': return <ManagePage />
    case 'admin': return <AdminPanel />
    case 'me': return <ProfilePage />
    default: return role ? <SessionPage /> : null
  }
}

export default function App() {
  const session = useAuth()
  const route = useRoute()
  const [theme, toggleTheme] = useTheme()
  const section = route.split('/')[0]
  const today = new Date().toLocaleDateString('ru-RU', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'Asia/Almaty' })
  const guest = !session
  const authRoute = guest ? (section === 'register' ? 'register' : 'login') : null
  const title = TITLES[authRoute ?? section] ?? TITLES.session
  const active = section === 'defense' || section === 'protocol' ? 'queue' : section
  const items = session ? NAV.filter(item => item.visible(session.user.role)) : []
  return <div className="app-shell"><a className="skip-link" href="#main-content" onClick={event => { event.preventDefault(); document.getElementById('main-content')?.focus() }}>К содержимому</a>
    <div className="gov-strip no-print"><div className="container"><span>Государственная экзаменационная комиссия · автоматизированное рабочее место</span>
      <button className="theme-button" onClick={toggleTheme} aria-label={theme === 'dark' ? 'Включить светлую тему' : 'Включить тёмную тему'}>{theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}<span>{theme === 'dark' ? 'Светлая тема' : 'Тёмная тема'}</span></button></div></div>
    <header className="site-header no-print"><div className="container header-row">
      <a className="brand" href="#session" aria-label="АРМ секретаря ГЭК — главная"><span className="brand-mark"><Landmark size={26} /></span><span className="brand-text"><strong>АРМ секретаря ГЭК</strong><small>Очередь защит, оценки комиссии и протоколы</small></span></a>
      <a className="profile" href={session ? '#me' : '#login'}><span className="avatar">{session ? session.user.name.slice(0, 1).toUpperCase() : <UserRound size={18} />}</span><span><strong>{session ? session.user.name : 'Войти'}</strong><small>{session ? roleName(session.user.role) : 'Вход не выполнен'}</small></span></a>
    </div>
      <nav className="main-nav" aria-label="Основная навигация"><div className="container">{items.map(item => <a key={item.id} href={`#${item.id}`} className={active === item.id ? 'active' : ''} aria-current={active === item.id ? 'page' : undefined}><item.icon size={18} /><span>{item.label}</span></a>)}
        {guest && <><a href="#login" className={authRoute === 'login' ? 'active' : ''}><LogIn size={18} /><span>Вход</span></a><a href="#register" className={authRoute === 'register' ? 'active' : ''}><UserPlus size={18} /><span>Регистрация</span></a></>}</div></nav></header>
    <main id="main-content" tabIndex={-1}><div className="container">
      <div className="page-heading no-print"><div className="breadcrumbs"><a href="#session">Главная</a><ChevronRight size={14} /><span>{title[0]}</span></div><h1>{title[1]}</h1><p className="date-label">{today}</p></div>
      {guest ? authRoute === 'register' ? <RegisterPage /> : <LoginPage /> : <Page route={route} role={session.user.role} />}
    </div></main>
    <footer className="site-footer no-print"><div className="container"><span>АРМ секретаря ГЭК · учебный проект · Кусымбаев А. Т., ИС-24 А-4</span><AuthorSignature /></div></footer>
  </div>
}
