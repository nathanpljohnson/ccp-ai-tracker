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

const s: Record<string, React.CSSProperties> = {
  wrap: { overflowX: 'auto' },
  table: { width: '100%', borderCollapse: 'collapse', fontSize: 13 },
  th: {
    padding: '8px 12px',
    textAlign: 'left',
    background: '#161b27',
    borderBottom: '1px solid #1e2a3a',
    color: '#64748b',
    fontSize: 11,
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    cursor: 'pointer',
    userSelect: 'none',
    whiteSpace: 'nowrap',
  },
  td: {
    padding: '10px 12px',
    borderBottom: '1px solid #0f1623',
    verticalAlign: 'top',
  },
  row: { cursor: 'pointer', transition: 'background 0.1s' },
  quote: {
    display: '-webkit-box',
    WebkitLineClamp: 2,
    WebkitBoxOrient: 'vertical',
    overflow: 'hidden',
    color: '#cbd5e1',
    maxWidth: 420,
  },
  speaker: { fontWeight: 600, color: '#e2e8f0', whiteSpace: 'nowrap' },
  date: { color: '#64748b', whiteSpace: 'nowrap', fontSize: 12 },
  tag: {
    display: 'inline-block',
    padding: '1px 6px',
    borderRadius: 10,
    background: '#1e2a3a',
    color: '#64748b',
    fontSize: 10,
    marginRight: 3,
    marginBottom: 2,
  },
  pagination: { display: 'flex', gap: 8, alignItems: 'center', marginTop: 16, justifyContent: 'flex-end' },
  pageBtn: {
    padding: '4px 12px',
    background: '#161b27',
    border: '1px solid #1e2a3a',
    borderRadius: 4,
    color: '#94a3b8',
    cursor: 'pointer',
    fontSize: 12,
  },
  empty: { padding: 40, textAlign: 'center', color: '#475569' },
}

const SORT_COLS = [
  { key: 'date', label: 'Date' },
  { key: 'speaker', label: 'Speaker' },
  { key: 'ai_safety_score', label: 'Safety score' },
]

export function StatementTable({ statements, total, page, pageSize, onPage, sortBy, sortDir, onSort }: Props) {
  const nav = useNavigate()
  const totalPages = Math.ceil(total / pageSize)

  return (
    <div>
      <div style={s.wrap}>
        <table style={s.table}>
          <thead>
            <tr>
              {SORT_COLS.map(col => (
                <th key={col.key} style={s.th} onClick={() => onSort(col.key)}>
                  {col.label} {sortBy === col.key ? (sortDir === 'asc' ? '↑' : '↓') : ''}
                </th>
              ))}
              <th style={s.th}>Quote</th>
              <th style={s.th}>Tags</th>
              <th style={s.th}>Source</th>
            </tr>
          </thead>
          <tbody>
            {statements.length === 0 ? (
              <tr><td colSpan={6} style={s.empty}>No statements found.</td></tr>
            ) : statements.map(stmt => (
              <tr
                key={stmt.id}
                style={s.row}
                onClick={() => nav(`/statement/${stmt.id}`)}
                onMouseEnter={e => (e.currentTarget.style.background = '#161b27')}
                onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
              >
                <td style={s.td}>
                  <span style={s.date}>{stmt.date || '—'}</span>
                </td>
                <td style={s.td}>
                  <div style={s.speaker}>{stmt.speaker}</div>
                  {stmt.role && <div style={{ fontSize: 11, color: '#475569', marginTop: 2 }}>{stmt.role}</div>}
                </td>
                <td style={s.td}>
                  <SafetyBadge
                    score={stmt.ai_safety_score}
                    summary={stmt.ai_safety_summary}
                    categories={stmt.ai_safety_categories}
                  />
                </td>
                <td style={s.td}>
                  <div style={s.quote}>{stmt.quote_en}</div>
                </td>
                <td style={s.td}>
                  {stmt.topic_tags.slice(0, 4).map(tag => (
                    <span key={tag} style={s.tag}>{tag}</span>
                  ))}
                </td>
                <td style={s.td}>
                  <a
                    href={stmt.source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{ color: '#3b82f6', fontSize: 12 }}
                    onClick={e => e.stopPropagation()}
                  >
                    {stmt.translation_source || 'Source ↗'}
                  </a>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div style={s.pagination}>
          <span style={{ fontSize: 12, color: '#475569' }}>
            {total} results — Page {page} of {totalPages}
          </span>
          <button style={s.pageBtn} disabled={page <= 1} onClick={() => onPage(page - 1)}>← Prev</button>
          <button style={s.pageBtn} disabled={page >= totalPages} onClick={() => onPage(page + 1)}>Next →</button>
        </div>
      )}
    </div>
  )
}
