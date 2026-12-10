import { useState } from 'react'
import { FolderPlus, Pencil, Trash2, UserPlus, Users } from 'lucide-react'
import { errorText, useAuth } from './auth-api'
import { apiFetch, can, useGroups, useLoader, useSelectedGroup, type AssessmentType, type Commission, type Defense } from './gek-api'
import { GroupPicker } from './Queue'

type DefenseFields = { student_name: string; assessment_type: AssessmentType; topic: string; supervisor: string; reviewer: string }

/** Форма карточки аттестации: добавление в конец очереди или редактирование. */
export function DefenseForm({ groupId, initial, onSaved, onCancel }: { groupId: number; initial?: Defense; onSaved: (d: Defense) => void; onCancel?: () => void }) {
  const empty: DefenseFields = { student_name: '', assessment_type: 'project', topic: '', supervisor: '', reviewer: '' }
  const [form, setForm] = useState<DefenseFields>(initial ? { student_name: initial.student_name, assessment_type: initial.assessment_type, topic: initial.topic, supervisor: initial.supervisor, reviewer: initial.reviewer } : empty)
  const [status, setStatus] = useState('')
  const [busy, setBusy] = useState(false)
  const exam = form.assessment_type === 'exam'
  const set = (key: keyof DefenseFields) => (e: { target: { value: string } }) => setForm({ ...form, [key]: e.target.value })
  function problem() {
    if (form.student_name.trim().length < 3) return 'Укажите ФИО студента (от 3 символов)'
    if (form.topic.trim().length < 3) return exam ? 'Укажите дисциплину экзамена' : 'Укажите тему дипломного проекта'
    if (!exam && (form.supervisor.trim().length < 3 || form.reviewer.trim().length < 3)) return 'Для дипломного проекта нужны руководитель и рецензент'
    return ''
  }
  async function submit() {
    const found = problem()
    if (found) { setStatus(found); return }
    setBusy(true); setStatus('')
    const body = exam ? { ...form, supervisor: '', reviewer: '' } : form
    try {
      const saved = initial ? await apiFetch<Defense>(`/defenses/${initial.id}`, { method: 'PATCH', body })
        : await apiFetch<Defense>('/defenses', { body: { ...body, group_id: groupId } })
      if (!initial) setForm(empty)
      setStatus(initial ? '' : `Добавлено: ${saved.student_name} (№${saved.order_no} в очереди)`)
      onSaved(saved)
    } catch (e) { setStatus(errorText(e)) } finally { setBusy(false) }
  }
  return <section className="panel settings-panel"><h3><UserPlus size={18} /> {initial ? 'Изменить аттестацию' : 'Добавить запись'}</h3>
    <form className="admin-form defense-form" noValidate onSubmit={e => { e.preventDefault(); void submit() }}>
      <label>Вид аттестации<select value={form.assessment_type} onChange={set('assessment_type')}><option value="project">Дипломный проект</option><option value="exam">Государственный экзамен</option></select></label>
      <label>ФИО студента<input maxLength={120} value={form.student_name} onChange={set('student_name')} /></label>
      <label>{exam ? 'Дисциплина' : 'Тема дипломного проекта'}<input maxLength={250} value={form.topic} onChange={set('topic')} /></label>
      {!exam && <><label>Руководитель<input maxLength={120} value={form.supervisor} onChange={set('supervisor')} /></label>
        <label>Рецензент<input maxLength={120} value={form.reviewer} onChange={set('reviewer')} /></label></>}
      <div className="button-row"><button className="primary compact" disabled={busy}>{busy ? 'Сохраняем…' : initial ? 'Сохранить' : 'Добавить в очередь'}</button>{onCancel && <button type="button" className="secondary compact" onClick={onCancel}>Отмена</button>}</div>
    </form>{status && <p className="small-note" role="status">{status}</p>}
    {exam && <p className="small-note">Для госэкзамена руководитель и рецензент не требуются.</p>}</section>
}

function GroupsPanel({ onChanged }: { onChanged: () => void }) {
  const session = useAuth()
  const groups = useGroups()
  const [name, setName] = useState('')
  const [specialty, setSpecialty] = useState('')
  const [status, setStatus] = useState('')
  async function create() {
    if (name.trim().length < 2) { setStatus('Название группы: от 2 до 60 символов'); return }
    try { const g = await apiFetch<{ id: number; name: string }>('/groups', { body: { name, specialty } }); localStorage.setItem('gek-group', String(g.id)); setName(''); setSpecialty(''); setStatus(`Группа ${g.name} создана и выбрана`); void groups.reload(); onChanged() }
    catch (e) { setStatus(errorText(e)) }
  }
  async function rename(id: number, current: string) {
    const value = window.prompt('Новое название группы', current)
    if (!value || value === current) return
    try { await apiFetch(`/groups/${id}`, { method: 'PATCH', body: { name: value } }); setStatus('Группа переименована'); void groups.reload(); onChanged() } catch (e) { setStatus(errorText(e)) }
  }
  async function remove(id: number, groupName: string) {
    if (!window.confirm(`Удалить группу ${groupName} со всеми аттестациями и оценками? Действие нельзя отменить.`)) return
    try { await apiFetch(`/groups/${id}`, { method: 'DELETE' }); setStatus(`Группа ${groupName} удалена`); void groups.reload(); onChanged() } catch (e) { setStatus(errorText(e)) }
  }
  return <section className="panel settings-panel"><h3><FolderPlus size={18} /> Группы</h3>
    <div className="table-scroll"><table className="practice-table"><thead><tr><th>Группа</th><th>Специальность</th><th>Завершено</th><th /></tr></thead>
      <tbody>{(groups.data ?? []).map(g => <tr key={g.id}><td><strong>{g.name}</strong></td><td>{g.specialty || '—'}</td><td>{g.completed} / {g.total}</td>
        <td><div className="button-row admin-actions"><button className="text-button" aria-label={`Переименовать ${g.name}`} onClick={() => rename(g.id, g.name)}><Pencil size={16} /></button>
          {session?.user.role === 'admin' && <button className="text-button" aria-label={`Удалить ${g.name}`} onClick={() => remove(g.id, g.name)}><Trash2 size={16} /></button>}</div></td></tr>)}</tbody></table></div>
    <form className="admin-form" noValidate onSubmit={e => { e.preventDefault(); void create() }}>
      <label>Новая группа<input maxLength={60} placeholder="ИС-24 Б1" value={name} onChange={e => setName(e.target.value)} /></label>
      <label>Специальность<input maxLength={150} value={specialty} onChange={e => setSpecialty(e.target.value)} /></label>
      <button className="primary compact">Создать группу</button></form>
    {status && <p className="small-note" role="status">{status}</p>}</section>
}

function CommissionPanel() {
  const session = useAuth()
  const isAdmin = session?.user.role === 'admin'
  const { data, error, setData } = useLoader(() => apiFetch<Commission>('/commission'), [])
  const [status, setStatus] = useState('')
  if (error) return <div className="error-box" role="alert">{error}</div>
  if (!data) return null
  async function save() {
    try {
      const saved = await apiFetch<Commission>('/commission', { method: 'PATCH', body: { session_date: data!.session_date, secretary_name: data!.secretary_name, commission_title: data!.commission_title, members: data!.members.map(m => ({ full_name: m.full_name })) } })
      setData(saved); setStatus('Состав комиссии и реквизиты сохранены')
    } catch (e) { setStatus(errorText(e)) }
  }
  const update = (index: number, full_name: string) => setData({ ...data, members: data.members.map((m, i) => i === index ? { ...m, full_name } : m) })
  return <section className="panel settings-panel"><h3><Users size={18} /> Состав ГЭК и реквизиты протокола</h3>
    {!isAdmin && <p className="small-note">Изменять состав комиссии может только администратор.</p>}
    <form className="admin-form commission-form" noValidate onSubmit={e => { e.preventDefault(); void save() }}>
      <fieldset disabled={!isAdmin}>
        <label>Дата заседания<input type="date" value={data.session_date} onChange={e => setData({ ...data, session_date: e.target.value })} /></label>
        <label>Секретарь (Фамилия И. О.)<input maxLength={100} value={data.secretary_name} onChange={e => setData({ ...data, secretary_name: e.target.value })} /></label>
        <label className="wide">Название комиссии<input maxLength={150} value={data.commission_title} onChange={e => setData({ ...data, commission_title: e.target.value })} /></label>
        {data.members.map((m, i) => <label key={m.id}>{m.title}<input maxLength={100} value={m.full_name} onChange={e => update(i, e.target.value)} />
          <small className="small-note">{m.account_username ? `аккаунт: ${m.account_username}` : 'аккаунт не привязан'}</small></label>)}
      </fieldset>
      {isAdmin && <button className="primary compact">Сохранить состав</button>}
    </form>{status && <p className="small-note" role="status">{status}</p>}
    <p className="small-note">Перед официальной печатью замените примерные ФИО на реальный состав ГЭК.</p></section>
}

/** Раздел «Управление» для администратора и секретаря: группы, записи очереди, состав комиссии. */
export default function ManagePage() {
  const session = useAuth()
  const groups = useGroups()
  const [groupId, setGroupId] = useSelectedGroup(groups.data ?? [])
  if (!session) return null
  if (!can.edit(session.user.role)) return <section className="panel settings-panel" role="alert"><h2>Доступ запрещён</h2><p className="small-note">Раздел доступен администратору и секретарю.</p></section>
  return <div className="gek-stack">
    <GroupsPanel onChanged={groups.reload} />
    {groupId && groups.data && <><div className="catalogue-toolbar"><GroupPicker groups={groups.data} value={groupId} onChange={setGroupId} /></div>
      <DefenseForm groupId={groupId} onSaved={() => void groups.reload()} /></>}
    <CommissionPanel />
  </div>
}
