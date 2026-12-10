import { ArrowRight, CheckCircle2, ClipboardList, FileText, Gavel, Hourglass, RefreshCw, SkipForward } from 'lucide-react'
import { useAuth } from './auth-api'
import { apiFetch, can, fmt, formatDate, useLoader, type Overview } from './gek-api'

/** Главный экран «Заседание»: ход защит по всем группам и то, что ждёт текущего пользователя. */
export default function SessionPage() {
  const session = useAuth()
  const { data, error, reload } = useLoader(() => apiFetch<Overview>('/overview'), [], 5000)
  if (error) return <div className="error-box" role="alert">{error}<button className="text-button" onClick={reload}><RefreshCw size={16} />Повторить</button></div>
  if (!data || !session) return <p className="small-note" role="status">Загружаем ход заседания…</p>
  const role = session.user.role
  return <div className="gek-stack">
    <section className="welcome-card"><div><span className="eyebrow">ЗАСЕДАНИЕ ГЭК · {formatDate(data.session_date).toUpperCase()}</span>
      <h2>Завершено {data.completed} из {data.total} аттестаций</h2>
      <p>Вы вошли как {data.role_name}. Данные обновляются каждые 5 секунд: оценки других членов комиссии появятся сами.</p>
      <div className="button-row"><a className="primary" href="#queue">Открыть очередь<ArrowRight size={17} /></a>{can.protocol(role) && <a className="secondary on-banner" href="#stats">Статистика</a>}</div></div></section>
    <div className="analytics-stats">
      <div className="stat-card"><span className="stat-icon lilac"><ClipboardList size={20} /></span><strong>{data.total}</strong><span>Аттестаций в {data.groups} групп(ах)</span></div>
      <div className="stat-card"><span className="stat-icon yellow"><CheckCircle2 size={20} /></span><strong>{data.progress_percent}<small>%</small></strong><span>Завершено: {data.completed}, осталось {data.remaining}</span></div>
      <div className="stat-card"><span className="stat-icon lilac"><SkipForward size={20} /></span><strong>{data.skipped}</strong><span>Пропущено — можно вернуться</span></div>
      <div className="stat-card"><span className="stat-icon yellow"><FileText size={20} /></span><strong>{data.protocols}</strong><span>Протоколов · средний итог {fmt(data.average_final_grade)}</span></div>
    </div>
    <div className="level-strip"><span>Ход заседания</span><div className="progress-track" role="progressbar" aria-label="Завершено аттестаций" aria-valuenow={data.progress_percent} aria-valuemin={0} aria-valuemax={100}><span style={{ width: `${data.progress_percent}%` }} /></div><span>{data.completed} / {data.total}</span></div>
    <div className="analytics-columns">
      <section className="panel"><h3><Gavel size={18} /> Сейчас защищаются</h3>
        {data.current.length ? <ul className="gek-list">{data.current.map(d => <li key={d.id}><a href={`#defense/${d.id}`}><strong>{d.student_name}</strong><span>{d.group_name} · {d.assessment_name}</span><span>Оценок {d.scored} из {d.members_total} · средний {fmt(d.average)}</span></a></li>)}</ul>
          : <p className="small-note">Текущих защит нет. Секретарь вызывает студента в очереди.</p>}</section>
      {role === 'secretary' ? <section className="panel"><h3><Hourglass size={18} /> Подсказка секретарю</h3><p className="small-note">Добавляйте группы и карточки в разделе «Управление», ведите очередь кнопкой «Пропустить и дальше», формируйте протокол после подтверждения итога председателем.</p></section>
        : <section className="panel"><h3><Hourglass size={18} /> Ждут вашей оценки</h3>
          {session.user.member_id === null && role !== 'admin' ? <p className="notice-box">Аккаунт ещё не связан с членом комиссии — обратитесь к администратору.</p>
            : data.awaiting_my_score.length ? <ul className="gek-list">{data.awaiting_my_score.map(d => <li key={d.id}><a href={`#defense/${d.id}`}><strong>{d.student_name}</strong><span>{d.group_name} · {d.status === 'skipped' ? 'пропущен' : 'защищается'}</span></a></li>)}</ul>
              : <p className="small-note">Все доступные защиты вами оценены.</p>}</section>}
    </div>
    {can.confirm(role) && data.ready_to_confirm.length > 0 && <section className="panel"><h3><CheckCircle2 size={18} /> Готовы к подтверждению итога</h3>
      <ul className="gek-list">{data.ready_to_confirm.map(d => <li key={d.id}><a href={`#defense/${d.id}`}><strong>{d.student_name}</strong><span>{d.group_name} · средний {fmt(d.average)} · рекомендуется «{d.suggested_grade_name}»</span></a></li>)}</ul></section>}
  </div>
}
