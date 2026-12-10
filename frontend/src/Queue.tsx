import { useState } from 'react'
import { RefreshCw, Search, SkipForward } from 'lucide-react'
import { errorText, useAuth } from './auth-api'
import { apiFetch, apiPage, can, fmt, navigate, useGroups, useLoader, useSelectedGroup, type Defense, type Group } from './gek-api'

export function GroupPicker({ groups, value, onChange }: { groups: Group[]; value: number | null; onChange: (id: number) => void }) {
  return <label className="group-picker">Группа<select value={value ?? ''} onChange={e => onChange(Number(e.target.value))}>
    {groups.map(g => <option key={g.id} value={g.id}>{g.name} · {g.completed}/{g.total}</option>)}</select></label>
}

/** Очередь защит группы: поиск, фильтры, сортировка; переход к карточке аттестации. */
export default function QueuePage() {
  const session = useAuth()
  const groups = useGroups()
  const [groupId, setGroupId] = useSelectedGroup(groups.data ?? [])
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [type, setType] = useState('')
  const [sort, setSort] = useState('order_no')
  const [notice, setNotice] = useState('')
  const params = new URLSearchParams({ sort_by: sort, order: sort === 'average' || sort === 'final_grade' ? 'desc' : 'asc', limit: '200' })
  if (groupId) params.set('group_id', String(groupId))
  if (search.trim()) params.set('search', search.trim())
  if (status) params.set('status', status)
  if (type) params.set('assessment_type', type)
  const list = useLoader(() => groupId ? apiPage<Defense[]>(`/defenses?${params}`) : Promise.resolve({ items: [], total: 0 }), [groupId, search, status, type, sort], 5000)
  if (!session) return null
  if (groups.error) return <div className="error-box" role="alert">{groups.error}</div>
  if (groups.data && !groups.data.length) return <section className="panel"><h3>Групп пока нет</h3><p className="small-note">{can.edit(session.user.role) ? 'Создайте группу в разделе «Управление».' : 'Секретарь ещё не создал группы.'}</p></section>
  async function next() {
    try {
      const current = await apiFetch<Defense>(`/groups/${groupId}/next`, { method: 'POST' })
      setNotice(`Вызван(а): ${current.student_name}`); void list.reload(); void groups.reload()
    } catch (e) { setNotice(errorText(e)) }
  }
  const rows = list.data?.items ?? []
  return <div className="gek-stack">
    <div className="catalogue-toolbar queue-toolbar">
      <GroupPicker groups={groups.data ?? []} value={groupId} onChange={setGroupId} />
      <label className="search-input"><Search size={17} /><span className="sr-only">Поиск</span><input placeholder="ФИО, тема, дисциплина или руководитель" maxLength={80} value={search} onChange={e => setSearch(e.target.value)} /></label>
      <select aria-label="Фильтр по состоянию" value={status} onChange={e => setStatus(e.target.value)}><option value="">Все состояния</option><option value="current">Защищается</option><option value="waiting">В очереди</option><option value="skipped">Пропущены</option><option value="done">Завершены</option></select>
      <select aria-label="Вид аттестации" value={type} onChange={e => setType(e.target.value)}><option value="">Все виды</option><option value="project">Дипломный проект</option><option value="exam">Госэкзамен</option></select>
      <select aria-label="Сортировка" value={sort} onChange={e => setSort(e.target.value)}><option value="order_no">По очереди</option><option value="student_name">По ФИО</option><option value="average">По среднему баллу</option><option value="final_grade">По итогу</option></select>
      {can.queue(session.user.role) && <button className="primary compact" onClick={next}><SkipForward size={16} />Пропустить и дальше</button>}
    </div>
    {notice && <p className="small-note" role="status">{notice}</p>}
    {list.error && <div className="error-box" role="alert">{list.error}<button className="text-button" onClick={list.reload}><RefreshCw size={16} />Повторить</button></div>}
    <p className="small-note">Найдено: {list.data?.total ?? '…'}. Нажмите на строку, чтобы открыть карточку и оценки.</p>
    <div className="table-scroll"><table className="practice-table queue-table"><thead><tr><th>№</th><th>Студент</th><th>Вид / тема</th><th>Оценки</th><th>Средний</th><th>Итог</th><th>Состояние</th></tr></thead>
      <tbody>{rows.map(d => <tr key={d.id} className={`status-${d.status}`} tabIndex={0} onClick={() => navigate(`defense/${d.id}`)} onKeyDown={e => { if (e.key === 'Enter') navigate(`defense/${d.id}`) }}>
        <td>{d.order_no}</td><td><strong>{d.student_name}</strong></td><td><small className="small-note">{d.assessment_name}</small><br />{d.topic}</td>
        <td>{d.scored}/{d.members_total}</td><td>{fmt(d.average)}</td><td>{d.final_grade_name ?? '—'}{d.protocol_number ? <><br /><small className="small-note">протокол №{d.protocol_number}</small></> : null}</td>
        <td><span className={`status-pill ${d.status}`}>{d.status_name}</span></td></tr>)}</tbody></table></div>
    {!list.loading && !rows.length && <p className="small-note">Ничего не найдено. Измените поиск или фильтры.</p>}
  </div>
}
