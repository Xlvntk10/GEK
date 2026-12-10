import { Award, BarChart3, CheckCircle2, Percent } from 'lucide-react'
import { apiFetch, fmt, GRADES, useGroups, useLoader, useSelectedGroup, type Statistics } from './gek-api'
import { GroupPicker } from './Queue'

/** Столбчатая диаграмма распределения итоговых оценок (SVG, цвета темы «Постер»). */
function GradeChart({ grades }: { grades: Statistics['grades'] }) {
  const values = GRADES.map(g => ({ ...g, count: grades[String(g.value) as keyof typeof grades] }))
  const max = Math.max(1, ...values.map(v => v.count))
  return <svg className="activity-chart" viewBox="0 0 420 170" role="img" aria-label={`Итоговые оценки: ${values.map(v => `${v.name} — ${v.count}`).join('; ')}`}>
    <line x1="10" y1="130" x2="410" y2="130" stroke="var(--border)" />
    {values.map((v, i) => { const h = v.count / max * 100; const x = 30 + i * 100; return <g key={v.value}>
      <rect x={x} y={130 - h} width="56" height={h} rx="4" fill={i % 2 ? 'var(--primary-light)' : 'var(--primary)'} />
      <text x={x + 28} y={Math.max(14, 122 - h)} textAnchor="middle" fill="var(--text)" fontSize="13" fontWeight="700">{v.count}</text>
      <text x={x + 28} y="150" textAnchor="middle" fill="var(--muted)" fontSize="11">{v.value} · {v.name.slice(0, 5)}.</text></g> })}
  </svg>
}

/** Статистика выбранной группы: ход заседания, качество, успеваемость, ведомость. */
export default function StatsPage() {
  const groups = useGroups()
  const [groupId, setGroupId] = useSelectedGroup(groups.data ?? [])
  const { data: s, error } = useLoader(() => groupId ? apiFetch<Statistics>(`/groups/${groupId}/statistics`) : Promise.resolve(null), [groupId], 10000)
  if (groups.data && !groups.data.length) return <p className="small-note">Групп пока нет.</p>
  return <div className="gek-stack">
    <div className="catalogue-toolbar"><GroupPicker groups={groups.data ?? []} value={groupId} onChange={setGroupId} /><button className="secondary compact no-print" onClick={() => window.print()}>Печать ведомости</button></div>
    {error && <div className="error-box" role="alert">{error}</div>}
    {s && <>
      <div className="analytics-stats">
        <div className="stat-card"><span className="stat-icon lilac"><CheckCircle2 size={20} /></span><strong>{s.completed}<small>/{s.total}</small></strong><span>Завершено · {s.progress_percent}%</span></div>
        <div className="stat-card"><span className="stat-icon yellow"><Award size={20} /></span><strong>{fmt(s.average_final_grade)}</strong><span>Средняя итоговая оценка</span></div>
        <div className="stat-card"><span className="stat-icon lilac"><Percent size={20} /></span><strong>{fmt(s.quality_percent, 1)}<small>%</small></strong><span>Качество знаний (5 и 4)</span></div>
        <div className="stat-card"><span className="stat-icon yellow"><BarChart3 size={20} /></span><strong>{fmt(s.success_percent, 1)}<small>%</small></strong><span>Успеваемость (3, 4, 5)</span></div>
      </div>
      <div className="analytics-columns">
        <section className="panel"><h3>Итоговые оценки</h3><GradeChart grades={s.grades} />
          <p className="small-note">Пропущено: {s.by_status.skipped} · в очереди: {s.by_status.waiting} · протоколов: {s.protocols} · дипломных проектов: {s.by_type.project}, госэкзаменов: {s.by_type.exam}</p></section>
        <section className="panel"><h3>Оценки членов комиссии</h3><div className="table-scroll"><table className="practice-table"><thead><tr><th>Член комиссии</th><th>Оценок</th><th>Средняя</th></tr></thead>
          <tbody>{s.per_member.map(m => <tr key={m.member_id}><td>{m.full_name}{m.position === 0 && <small className="small-note"> · председатель</small>}</td><td>{m.scores}</td><td>{fmt(m.average)}</td></tr>)}</tbody></table></div>
          <p className="small-note">Средний балл всех аттестаций с оценками: {fmt(s.average_score)}.</p></section>
      </div>
      <section className="panel"><h3>Ведомость группы {s.group.name}</h3><div className="table-scroll"><table className="practice-table"><thead><tr><th>№</th><th>Студент</th><th>Вид</th><th>Средний</th><th>Итог</th><th>Протокол</th></tr></thead>
        <tbody>{s.ledger.map(r => <tr key={r.id}><td>{r.order_no}</td><td><a className="text-button" href={`#defense/${r.id}`}>{r.student_name}</a></td><td>{r.assessment_name}</td><td>{fmt(r.average)}</td><td>{r.final_grade ? `${r.final_grade} (${r.final_grade_name})` : '—'}</td><td>{r.protocol_number ? `№${r.protocol_number}` : '—'}</td></tr>)}</tbody></table></div>
        <p className="small-note">Качество = (отлично + хорошо) / завершённые × 100 %. Успеваемость = (оценки 3–5) / завершённые × 100 %. Формулы — в CALCULATIONS.md.</p></section>
    </>}
  </div>
}
