import { version } from '../package.json'

export const AUTHOR_SIGNATURE = 'Made by Kusymbaev Alan'

export function AuthorSignature() {
  return <p className="author-signature">{AUTHOR_SIGNATURE}</p>
}

/** Сведения о приложении для профиля и документации. */
export const ABOUT = {
  name: 'АРМ секретаря ГЭК',
  author: 'Кусымбаев А. Т., группа ИС-24 А-4',
  purpose: 'Автоматизированное рабочее место секретаря государственной экзаменационной комиссии',
  version,
  technologies: ['React · TypeScript · Vite', 'Python · FastAPI · SQLModel · Alembic', 'SQLite', 'Flutter (мобильное приложение)'],
}
