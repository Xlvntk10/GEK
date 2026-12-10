import { useState } from 'react'
import { ArrowLeft, CheckCircle2, FileText, Megaphone, Pencil, RefreshCw, RotateCcw, SkipForward, Trash2 } from 'lucide-react'
import { errorText, useAuth } from './auth-api'
import { apiFetch, can, fmt, formatDate, GRADES, navigate, useLoader, type Defense, type ScoreRow } from './gek-api'
import { DefenseForm } from './Manage'

const SCORABLE = ['current', 'skipped']

function ScoreButtons({ row, editable, onPick }: { row: ScoreRow; editable: boolean; onPick: (value: number) => void }) {
  return <div className="score-buttons" role="group" aria-label={`Оценка: ${row.member_name}`}>
    {[2, 3, 4, 5].map(value => <button key={value} type="button" className={row.value === value ? 'selected' : ''} aria-pressed={row.value === value}
      disabled={!editable} onClick={() => onPick(value)}>{value}</button>)}
  </div>
}

/** Карточка аттестации: данные студента, оценки пяти членов комиссии, итог, очередь и протокол. */
export default function DefenseCard({ id }: { id: number }) {
  const session = useAuth()
  const card = useLoader(() => apiFetch<Defense>(`/defenses/${id}`), [id], 4000)
  const [notice, setNotice] = useState('')
  const [final, setFinal] = useState<number | ''>('')
  const [editing, setEditing] = useState(false)
  if (!session) return null
  if (card.error && !card.data) return <div className="error-box" role="alert">{card.error}<a className="text-button" href="#queue">К очереди</a></div>
  const loaded = card.data
  if (!loaded) return <p className="small-note" role="status">Загружаем карточку…</p>
  const d = loaded
  const { role, member_id } = session.user
  const open = SCORABLE.includes(d.status) && d.final_grade === null
  const complete = d.scored === d.members_total

  async function act(path: string, body?: unknown, method = 'POST', done = '') {
    try {
      const result = await apiFetch<Defense | undefined>(path, { method, body })
      if (result && 'id' in result) card.setData(result)
      setNotice(done)
      return result
    } catch (e) { setNotice(errorText(e)); return undefined }
  }
  const score = (row: ScoreRow, value: number) => act(`/defenses/${d.id}/score`, role === 'admin' ? { value, member_id: row.member_id } : { value }, 'PUT', `Оценка ${value} сохранена: ${row.member_name}`)
  async function next() {
    const current = await act(`/groups/${d.group_id}/next`, undefined, 'POST')
    if (current) navigate(`defense/${current.id}`)
  }
  async function remove() {
    if (!window.confirm(`Удалить аттестацию «${d.student_name}» вместе с оценками? Действие нельзя отменить.`)) return
    try { await apiFetch(`/defenses/${d.id}`, { method: 'DELETE' }); navigate('queue') } catch (e) { setNotice(errorText(e)) }
  }

  if (editing) return <DefenseForm groupId={d.group_id} initial={d} onSaved={saved => { card.setData(saved); setEditing(false); setNotice('Изменения сохранены') }} onCancel={() => setEditing(false)} />
  return <div className="gek-stack">
    <a className="text-button back-link" href="#queue"><ArrowLeft size={16} />К очереди группы {d.group_name}</a>
    <section className="panel defense-head">
      <div className="section-heading"><div><span className="eyebrow green">{d.assessment_name.toUpperCase()} · №{d.order_no} В ОЧЕРЕДИ</span><h2>{d.student_name}</h2></div><span className={`status-pill ${d.status}`}>{d.status_name}</span></div>
      <dl className="defense-details">
        <div><dt>Группа</dt><dd>{d.group_name}</dd></div>
        <div><dt>{d.assessment_type === 'exam' ? 'Дисциплина' : 'Тема проекта'}</dt><dd>{d.topic}</dd></div>
        {d.assessment_type === 'project' && <><div><dt>Руководитель</dt><dd>{d.supervisor}</dd></div><div><dt>Рецензент</dt><dd>{d.reviewer}</dd></div></>}
      </dl>
    </section>

    <section className="panel"><div className="section-heading"><h3>Оценки комиссии</h3><span className="small-note">{d.scored} из {d.members_total} · обновляется автоматически</span></div>
      {!open && d.final_grade === null && <p className="notice-box">{d.status === 'waiting' ? 'Защита ещё не началась: оценивать можно текущего или пропущенного студента.' : 'Оценивание закрыто.'}</p>}
      <div className="score-grid">{d.scores.map(row => {
        const mine = row.member_id === member_id
        const editable = open && can.score(role) && (role === 'admin' || mine)
        return <div key={row.member_id} className={`score-row${mine ? ' mine' : ''}`}><div><strong>{row.member_name}</strong><small>{row.title}{mine ? ' · это вы' : ''}</small></div>
          <ScoreButtons row={row} editable={editable} onPick={value => void score(row, value)} /></div>
      })}</div>
      <div className="score-summary">
        <div><span>Средний балл</span><strong>{fmt(d.average)}</strong></div>
        <div><span>По среднему</span><strong>{d.suggested_grade_name ?? '—'}</strong></div>
        <div><span>Итог комиссии</span><strong>{d.final_grade_name ?? 'не подтверждён'}</strong></div>
      </div>
      <p className="small-note">Средний балл — подсказка. Итоговую оценку председатель фиксирует по решению комиссии, она может отличаться от округления.</p>
    </section>

    {can.confirm(role) && open && <section className="panel confirm-panel"><h3><CheckCircle2 size={18} /> Решение комиссии</h3>
      {complete ? <form className="admin-form" onSubmit={e => { e.preventDefault(); if (final) void act(`/defenses/${d.id}/confirm`, { final_grade: final }, 'POST', 'Итог подтверждён, оценки закрыты') }}>
        <label>Итоговая оценка<select required value={final} onChange={e => setFinal(e.target.value ? Number(e.target.value) : '')}><option value="">Выберите…</option>{GRADES.map(g => <option key={g.value} value={g.value}>{g.value} — {g.name}{g.value === d.suggested_grade ? ' (по среднему)' : ''}</option>)}</select></label>
        <button className="primary compact" disabled={!final}>Подтвердить результат</button></form>
        : <p className="small-note">Подтверждение станет доступно после всех {d.members_total} оценок (сейчас {d.scored}).</p>}
    </section>}

    {d.final_grade !== null && <p className="notice-box" role="status">Итог подтверждён {formatDate(d.confirmed_at, true)}: «{d.final_grade_name}». {d.protocol_number ? `Протокол №${d.protocol_number}.` : 'Протокол ещё не сформирован.'}</p>}
    {notice && <p className="small-note" role="status">{notice}</p>}
    {card.error && <div className="error-box" role="alert">{card.error}<button className="text-button" onClick={card.reload}><RefreshCw size={16} />Повторить</button></div>}

    <div className="button-row defense-actions">
      {can.queue(role) && d.status !== 'current' && d.final_grade === null && <button className="secondary compact" onClick={() => void act(`/defenses/${d.id}/call`, undefined, 'POST', 'Студент вызван к защите')}><Megaphone size={16} />Вызвать к защите</button>}
      {can.queue(role) && d.status === 'current' && <button className="secondary compact" onClick={next}><SkipForward size={16} />Пропустить и дальше</button>}
      {can.protocol(role) && d.final_grade !== null && !d.protocol_number && <button className="primary compact" onClick={async () => { if (await act(`/defenses/${d.id}/protocol`, undefined, 'POST', 'Протокол сформирован')) navigate(`protocol/${d.id}`) }}><FileText size={16} />Сформировать протокол</button>}
      <a className="secondary compact" href={`#protocol/${d.id}`}><FileText size={16} />{d.protocol_number ? `Протокол №${d.protocol_number}` : 'Черновик протокола'}</a>
      {can.edit(role) && (d.final_grade === null || role === 'admin') && <button className="secondary compact" onClick={() => setEditing(true)}><Pencil size={16} />Изменить данные</button>}
      {can.edit(role) && d.final_grade === null && <button className="text-button" onClick={remove}><Trash2 size={16} />Удалить</button>}
      {role === 'admin' && d.final_grade !== null && <button className="text-button" onClick={() => { if (window.confirm('Снять подтверждённый итог? Протокол будет аннулирован.')) void act(`/defenses/${d.id}/reopen`, undefined, 'POST', 'Итог снят, аттестация снова открыта') }}><RotateCcw size={16} />Снять итог</button>}
    </div>
  </div>
}
