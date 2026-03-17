import React from 'react'
import { useNavigate } from 'react-router-dom'
import { Statement } from '../api/client'
import { SafetyBadge } from './SafetyBadge'

interface Props {
  statements: Statement[]
  total: number
  page: number
  pageSize: number
  onPage: (p: number) => void
  sortBy: string
  sortDir: string
  onSort: (col: string) => void
}

const SORT_COLS = [
  { key: 'date', label: 'Date' },
  { key: 'speaker', label: 'Speaker' },
  { key: 'ai_safety_score', label: 'Safety' },
]

function pagesToShow(current: number, total: number): (number | '…')[] {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1)
  const pages: (number | '…')[] = [1]
  if (current > 3) pages.push('…')
  for (let p = Math.max(2, current - 1); p <= Math.min(total - 1, current + 1); p++) pages.push(p)
  if (current < total - 2) pages.push('…')
  pages.push(total)
  return pages
}

export function StatementTable({ statements, total, page, pageSize, onPage, sortBy, sortDir, onSort }: Props) {
  const nav = useNavigate()
  const totalPages = Math.ceil(total / pageSize)

  return (
    <div>
      <div className="table-wrap">
        <table className="stmts">
          <thead>
            <tr>
              {SORT_COLS.map(col => (
                <th key={col.key} onClick={() => onSort(col.key)}>
                  {col.label}{' '}
                  {sortBy === col.key
                    ? (sortDir === 'asc' ? '↑' : '↓')
                    : <span style={{ opacity: .3 }}>↕</span>}
                </th>
              ))}
              <th>Statement</th>
              <th>Tags</th>
              <th>Source</th>
            </tr>
          </thead>
          <tbody>
            {statements.length === 0 ? (
              <tr className="empty-row">
                <td colSpan={6}>No statements match your filters.</td>
              </tr>
            ) : statements.map(stmt => (
              <tr key={stmt.id} onClick={() => nav(`/statement/${stmt.id}`)}>
                <td className="col-date">{stmt.date || '—'}</td>
                <td className="col-speaker">
                  <div className="sp-name">{stmt.speaker}</div>
                  {stmt.role && <div className="sp-role">{stmt.role}</div>}
                </td>
                <td>
                  <SafetyBadge
                    score={stmt.ai_safety_score}
                    summary={stmt.ai_safety_summary}
                    categories={stmt.ai_safety_categories}
                  />
                </td>
                <td><div className="col-quote">{stmt.quote_en}</div></td>
                <td className="col-tags">
                  {stmt.topic_tags.slice(0, 4).map(tag => (
                    <span key={tag}>{tag}</span>
                  ))}
                  {stmt.topic_tags.length > 4 && (
                    <span style={{ color: 'var(--text-dim)' }}>+{stmt.topic_tags.length - 4}</span>
                  )}
                </td>
                <td className="col-src">
                  <a
                    href={stmt.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={e => e.stopPropagation()}
                    title={stmt.source_url}
                  >
                    {(stmt.translation_source || 'Source').split(/[\s(]/)[0]} ↗
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="pagination">
          <span className="info">{total.toLocaleString()} results</span>
          <button className="btn btn-ghost btn-sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>← Prev</button>
          {pagesToShow(page, totalPages).map((p, i) =>
            p === '…'
              ? <span key={`e${i}`} className="page-ellipsis">…</span>
              : <button
                  key={p}
                  className={`page-num${p === page ? ' active' : ''}`}
                  onClick={() => onPage(p as number)}
                >
                  {p}
                </button>
          )}
          <button className="btn btn-ghost btn-sm" disabled={page >= totalPages} onClick={() => onPage(page + 1)}>Next →</button>
        </div>
      )}
    </div>
  )
}
