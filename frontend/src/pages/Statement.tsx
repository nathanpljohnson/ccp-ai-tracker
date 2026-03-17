import React from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { fetchStatement } from '../api/client'
import { SafetyBadge } from '../components/SafetyBadge'

function MetaItem({ label, value, bold }: { label: string; value?: string | null; bold?: boolean }) {
  if (!value) return null
  return (
    <div className="meta-item">
      <div className="meta-label">{label}</div>
      <div className={`meta-value${bold ? ' bold' : ''}`}>{value}</div>
    </div>
  )
}

export function StatementDetail() {
  const { id } = useParams<{ id: string }>()
  const nav = useNavigate()

  const { data: stmt, isLoading, error } = useQuery({
    queryKey: ['statement', id],
    queryFn: () => fetchStatement(Number(id)),
    enabled: !!id,
  })

  if (isLoading) {
    return (
      <div className="detail-page">
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {[200, 400, 100, 300].map(w => (
            <div key={w} className="skeleton" style={{ height: 20, width: w, maxWidth: '100%' }} />
          ))}
        </div>
      </div>
    )
  }

  if (error || !stmt) {
    return (
      <div className="detail-page">
        <button className="back-btn" onClick={() => nav(-1)}>← Back</button>
        <div className="error-state">Statement not found.</div>
      </div>
    )
  }

  return (
    <div className="detail-page">
      <button className="back-btn" onClick={() => nav(-1)}>← Back to list</button>

      <div className="detail-card">
        {/* ── Meta grid ── */}
        <div className="meta-grid">
          <MetaItem label="Speaker" value={stmt.speaker} bold />
          <MetaItem label="Role" value={stmt.role} />
          <MetaItem label="Organization" value={stmt.organization} />
          <MetaItem label="Date" value={stmt.date} />
          <MetaItem label="Venue / Event" value={stmt.venue_event} />
          <div className="meta-item">
            <div className="meta-label">AI Safety</div>
            <SafetyBadge
              score={stmt.ai_safety_score}
              summary={stmt.ai_safety_summary}
              categories={stmt.ai_safety_categories}
            />
          </div>
        </div>

        {/* ── English quote ── */}
        <div className="section-title">Statement (English)</div>
        <div className="quote-block">{stmt.quote_en}</div>

        {/* ── Chinese original ── */}
        {stmt.quote_zh && (
          <>
            <div className="section-title">Original Chinese (中文原文)</div>
            <div className="quote-block zh">{stmt.quote_zh}</div>
          </>
        )}

        {/* ── Safety analysis ── */}
        {stmt.ai_safety_score != null && (
          <>
            <div className="section-title">AI Safety Analysis</div>
            <div className="safety-box">
              <p className="safety-summary">{stmt.ai_safety_summary || 'No summary available.'}</p>
              {stmt.ai_safety_categories.length > 0 && (
                <div>
                  {stmt.ai_safety_categories.map(c => (
                    <span key={c} className="cat-tag">{c.replace(/_/g, ' ')}</span>
                  ))}
                </div>
              )}
            </div>
          </>
        )}

        {/* ── Topic tags ── */}
        {stmt.topic_tags.length > 0 && (
          <>
            <div className="section-title">Topics</div>
            <div>
              {stmt.topic_tags.map(t => (
                <span key={t} className="topic-tag">{t}</span>
              ))}
            </div>
          </>
        )}

        {/* ── Linked policy docs ── */}
        {stmt.linked_policy_docs.length > 0 && (
          <>
            <div className="section-title">Linked Policy Documents</div>
            <ul style={{ paddingLeft: 18, fontSize: '.875rem' }}>
              {stmt.linked_policy_docs.map((doc, i) => (
                <li key={i} style={{ marginBottom: 4 }}>
                  <a href={doc.url} target="_blank" rel="noopener noreferrer">{doc.title}</a>
                </li>
              ))}
            </ul>
          </>
        )}

        {/* ── Source ── */}
        <div className="section-title">Source</div>
        <div className="source-row">
          {stmt.translation_source && (
            <span style={{ color: 'var(--text-muted)' }}>
              Translation: <span style={{ color: 'var(--text)' }}>{stmt.translation_source}</span>
            </span>
          )}
          <a href={stmt.source_url} target="_blank" rel="noopener noreferrer">
            Original source ↗
          </a>
        </div>

        <div className="timestamp">
          Scraped {new Date(stmt.scraped_at).toLocaleString()}
          {stmt.tagged_at && ` · Tagged ${new Date(stmt.tagged_at).toLocaleString()}`}
        </div>
      </div>
    </div>
  )
}
