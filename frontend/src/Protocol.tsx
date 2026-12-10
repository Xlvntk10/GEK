import { ArrowLeft, Printer } from 'lucide-react'
import { apiFetch, fmt, formatDate, useLoader, type Protocol } from './gek-api'

/** Протокол заседания в формате образца преподавателя: строки «поле — значение» и таблица подписей. */
export default function ProtocolPage({ id }: { id: number }) {
  const { data: p, error } = useLoader(() => apiFetch<Protocol>(`/defenses/${id}/protocol`), [id])
  if (error) return <div className="error-box" role="alert">{error}</div>
  if (!p) return <p className="small-note" role="status">Готовим протокол…</p>
  const exam = p.assessment_type === 'exam'
  const number = p.number ? String(p.number).padStart(2, '0') : '—'
  const rows: [string, string][] = [
    ['Дата заседания', formatDate(p.session_date)],
    ['Обучающийся', p.student],
    ['Группа', p.group],
    [exam ? 'Дисциплина' : 'Тема проекта', p.topic],
    ...(exam ? [] : [['Руководитель', p.supervisor ?? '—'], ['Рецензент', p.reviewer ?? '—']] as [string, string][]),
    ['Оценки членов ГЭК', p.scores.map(s => s.value ?? '—').join(', ')],
    ['Средний балл', p.average === null ? 'Не рассчитан' : fmt(p.average)],
    ['Решение комиссии', p.final_grade ? `${p.final_grade_name} (${p.final_grade}) · ${p.final_grade_name_kz}` : 'Ожидает подтверждения'],
  ]
  return <div className="protocol-layout">
    <article className="protocol-sheet" aria-label="Протокол заседания ГЭК">
      <header><p>{p.commission_title}</p><h2>Протокол заседания ГЭК № {number}</h2>
        <p>{exam ? 'по сдаче государственного экзамена' : 'по защите дипломного проекта'}{p.draft ? ' · Черновик' : ''}</p></header>
      {rows.map(([label, value]) => <div className="protocol-row" key={label}><span>{label}</span><strong>{value}</strong></div>)}
      <div className="signatures"><h3>Подписи комиссии</h3>
        <div className="signature signature-header"><span>Должность</span><span>Фамилия И. О.</span><span>Подпись (қолы)</span></div>
        {p.signatures.map((s, i) => <div className="signature" key={i}><span>{s.role}</span><span className="signature-name">{s.name}</span><span className="signature-line" /><small>(қолы / подпись)</small></div>)}
      </div>
    </article>
    <aside className="panel protocol-actions no-print"><span className="eyebrow">{p.draft ? 'Черновик протокола' : 'Протокол готов'}</span>
      <p className="small-note">{p.draft ? 'Итог ещё не подтверждён. Этот документ нельзя считать окончательным протоколом.' : 'Проверьте данные перед печатью и подписанием членами комиссии.'}</p>
      <button className="primary" onClick={() => window.print()}><Printer size={16} />{p.draft ? 'Печать черновика' : 'Печать / PDF'}</button>
      <a className="secondary" href={`#defense/${id}`}><ArrowLeft size={16} />К карточке</a>
    </aside>
  </div>
}
