import React from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { fetchStatement } from '../api/client'
import { SafetyBadge } from '../components/SafetyBadge'

const s: Record<string, React.CSSProperties> = {
  page: { maxWidth: 900, margin: '0 auto', padding: '24px 16px' },
  back: {
    display: 'inline-block',
    marginBottom: 20,
    color: '#3b82f6',
    cursor: 'pointer',
    fontSize: 13,
    background: 'none',
    border: 'none',
    padding: 0,
  },
  card: {
    background: '#161b27',
    border: '1px solid #1e2a3a',
    borderRadius: 8,
    padding: 24,
  },
  meta: { display: 'flex', gap: 16, flexWrap: 'wrap', marginBottom: 20, alignItems: 'flex-start' },
  metaItem: {},
  metaLabel: { fontSize: 10, textTransform: 'uppercase', color: '#475569', letterSpacing: 1, marginBottom: 2 },
  metaValue: { fontSize: 14, color: '#e2e8f0' },
  sectionTitle: {
    fontSize: 12,
    textTransform: 'uppercase',
    color: '#475569',
    letterSpacing: 1,
    marginBottom: 8,
    marginTop: 20,
  },
  quote: {
    background: '#0f1623',
    borderLeft: '3px solid #3b82f6',
    padding: '12px 16px',
    borderRadius: '0 4px 4px 0',
    fontSize: 14,
    lineHeight: 1.7,
    color: '#cbd5e1',
  },
  quoteZh: {
    background: '#0f1623',
    borderLeft: '3px solid #f97316',
    padding: '12px 16px',
    borderRadius: '0 4px 4px 0',
    fontSize: 14,
    lineHeight: 1.7,
    color: '#cbd5e1',
    fontFamily: '"Noto Serif SC", serif',
  },
  tag: {
    display: 'inline-block',
    padding: '2px 8px',
    borderRadius: 10,
    background: '#1e2a3a',
    color: '#64748b',
    fontSize: 11,
    marginRight: 4,
    marginBottom: 4,
  },
  categoryTag: {
    display: 'inline-block',
    padding: '2px 8px',
    borderRadius: 10,
    background: '#1a2d4a',
    color: '#60a5fa',
    fontSize: 11,
    marginRight: 4,
    marginBottom: 4,
  },
  safetyBox: {
    background: '#0f1623',
    border: '1px solid #1e2a3a',
    borderRadius: 6,
    padding: '12px 16px',
    marginTop: 8,
  },
  link: { color: '#3b82f6', fontSize: 13 },
}

export function StatementDetail() {
  const { id } = useParams<{ id: string }>()
  const nav = useNavigate()

  const { data: stmt, isLoading, error } = useQuery({
    queryKey: ['statement', id],
    queryFn: () => fetchStatement(Number(id)),
    enabled: !!id,
  })

  if (isLoading) return <div style={{ padding: 40, textAlign: 'center', color: '#475569' }}>Loading...</div>
  if (error || !stmt) return <div style={{ padding: 40, textAlign: 'center', color: '#ef4444' }}>Statement not found.</div>

  return (
    <div style={s.page}>
      <button style={s.back} onClick={() => nav(-1)}>← Back</button>

      <div style={s.card}>
        <div style={s.meta}>
          <div style={s.metaItem}>
            <div style={s.metaLabel}>Speaker</div>
            <div style={{ ...s.metaValue, fontWeight: 700 }}>{stmt.speaker}</div>
          </div>
          {stmt.role && (
            <div style={s.metaItem}>
              <div style={s.metaLabel}>Role</div>
              <div style={s.metaValue}>{stmt.role}</div>
            </div>
          )}
          {stmt.organization && (
            <div style={s.metaItem}>
              <div style={s.metaLabel}>Organization</div>
              <div style={s.metaValue}>{stmt.organization}</div>
            </div>
          )}
          {stmt.date && (
            <div style={s.metaItem}>
              <div style={s.metaLabel}>Date</div>
              <div style={s.metaValue}>{stmt.date}</div>
            </div>
          )}
          {stmt.venue_event && (
            <div style={s.metaItem}>
              <div style={s.metaLabel}>Venue / Event</div>
              <div style={s.metaValue}>{stmt.venue_event}</div>
            </div>
          )}
          <div style={s.metaItem}>
            <div style={s.metaLabel}>AI Safety</div>
            <SafetyBadge
              score={stmt.ai_safety_score}
              summary={stmt.ai_safety_summary}
              categories={stmt.ai_safety_categories}
            />
          </div>
        </div>

        <div style={s.sectionTitle}>Statement (English)</div>
        <div style={s.quote}>{stmt.quote_en}</div>

        {stmt.quote_zh && (
          <>
            <div style={s.sectionTitle}>Original Chinese (中文)</div>
            <div style={s.quoteZh}>{stmt.quote_zh}</div>
          </>
        )}

        {stmt.ai_safety_score !== undefined && stmt.ai_safety_score !== null && (
          <>
            <div style={s.sectionTitle}>AI Safety Analysis</div>
            <div style={s.safetyBox}>
              <div style={{ marginBottom: 8, color: '#94a3b8', fontSize: 13 }}>
                {stmt.ai_safety_summary || 'No summary available.'}
              </div>
              {stmt.ai_safety_categories.length > 0 && (
                <div>
                  {stmt.ai_safety_categories.map(c => (
                    <span key={c} style={s.categoryTag}>{c.replace(/_/g, ' ')}</span>
                  ))}
                </div>
              )}
            </div>
          </>
        )}

        {stmt.topic_tags.length > 0 && (
          <>
            <div style={s.sectionTitle}>Topics</div>
            <div>{stmt.topic_tags.map(t => <span key={t} style={s.tag}>{t}</span>)}</div>
          </>
        )}

        {stmt.linked_policy_docs.length > 0 && (
          <>
            <div style={s.sectionTitle}>Linked Policy Documents</div>
            <ul style={{ paddingLeft: 16 }}>
              {stmt.linked_policy_docs.map((doc, i) => (
                <li key={i} style={{ marginBottom: 4 }}>
                  <a href={doc.url} target="_blank" rel="noopener noreferrer" style={s.link}>{doc.title}</a>
                </li>
              ))}
            </ul>
          </>
        )}

        <div style={s.sectionTitle}>Source</div>
        <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', fontSize: 13 }}>
          <div>
            <span style={{ color: '#475569' }}>Translation: </span>
            <span style={{ color: '#94a3b8' }}>{stmt.translation_source || 'Unknown'}</span>
          </div>
          <div>
            <a href={stmt.source_url} target="_blank" rel="noopener noreferrer" style={s.link}>
              Original source ↗
            </a>
          </div>
        </div>

        <div style={{ marginTop: 16, fontSize: 11, color: '#334155' }}>
          Scraped: {new Date(stmt.scraped_at).toLocaleString()}
          {stmt.tagged_at && ` · Tagged: ${new Date(stmt.tagged_at).toLocaleString()}`}
        </div>
      </div>
    </div>
  )
}
