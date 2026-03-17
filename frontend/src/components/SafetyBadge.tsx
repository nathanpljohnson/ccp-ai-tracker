import React, { useRef, useState } from 'react'

interface Props {
  score?: number | null
  summary?: string | null
  categories?: string[]
  size?: 'sm' | 'md'
}

function scoreColor(s: number) {
  if (s >= 0.8) return '#ef4444'
  if (s >= 0.6) return '#f97316'
  if (s >= 0.4) return '#eab308'
  if (s >= 0.2) return '#84cc16'
  return '#22c55e'
}

function scoreLabel(s: number) {
  if (s >= 0.8) return 'Critical'
  if (s >= 0.6) return 'High'
  if (s >= 0.4) return 'Moderate'
  if (s >= 0.2) return 'Low'
  return 'Minimal'
}

export function SafetyBadge({ score, summary, categories = [] }: Props) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLSpanElement>(null)

  if (score == null) {
    return <span className="badge-untagged">Untagged</span>
  }

  const color = scoreColor(score)

  return (
    <span
      ref={ref}
      className="badge"
      style={{ color, background: color + '1a', border: `1px solid ${color}44`, padding: '2px 8px', borderRadius: 4 }}
      onClick={() => setOpen(o => !o)}
      title="Click for safety analysis"
    >
      <span className="badge-dot" style={{ background: color }} />
      <span className="badge-label">{scoreLabel(score)} · {score.toFixed(2)}</span>
      {open && (summary || categories.length > 0) && (
        <span className="badge-tooltip">
          <div className="tt-score" style={{ color }}>{scoreLabel(score)} ({score.toFixed(2)})</div>
          {summary && <div className="tt-summary">{summary}</div>}
          {categories.length > 0 && (
            <div className="tt-cats">
              {categories.map(c => (
                <span key={c} className="tt-cat">{c.replace(/_/g, ' ')}</span>
              ))}
            </div>
          )}
        </span>
      )}
    </span>
  )
}
