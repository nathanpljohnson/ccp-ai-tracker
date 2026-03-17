import React, { useState } from 'react'

interface Props {
  score?: number
  summary?: string
  categories?: string[]
}

function scoreColor(score: number): string {
  if (score >= 0.8) return '#ef4444'   // red
  if (score >= 0.6) return '#f97316'   // orange
  if (score >= 0.4) return '#eab308'   // yellow
  if (score >= 0.2) return '#84cc16'   // lime
  return '#22c55e'                      // green
}

function scoreLabel(score: number): string {
  if (score >= 0.8) return 'Critical'
  if (score >= 0.6) return 'High'
  if (score >= 0.4) return 'Moderate'
  if (score >= 0.2) return 'Low'
  return 'Minimal'
}

const styles: Record<string, React.CSSProperties> = {
  badge: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: 6,
    padding: '2px 8px',
    borderRadius: 4,
    fontSize: 12,
    fontWeight: 600,
    cursor: 'pointer',
    border: '1px solid rgba(255,255,255,0.15)',
    position: 'relative',
  },
  dot: {
    width: 8,
    height: 8,
    borderRadius: '50%',
  },
  tooltip: {
    position: 'absolute',
    top: '110%',
    left: 0,
    zIndex: 100,
    background: '#1e2533',
    border: '1px solid rgba(255,255,255,0.15)',
    borderRadius: 6,
    padding: '10px 12px',
    width: 260,
    fontSize: 12,
    lineHeight: 1.5,
    boxShadow: '0 4px 20px rgba(0,0,0,0.4)',
  },
  untagged: {
    display: 'inline-flex',
    alignItems: 'center',
    padding: '2px 8px',
    borderRadius: 4,
    fontSize: 12,
    color: '#64748b',
    border: '1px solid #334155',
  },
}

export function SafetyBadge({ score, summary, categories = [] }: Props) {
  const [open, setOpen] = useState(false)

  if (score === undefined || score === null) {
    return <span style={styles.untagged}>Untagged</span>
  }

  const color = scoreColor(score)

  return (
    <span
      style={{ ...styles.badge, background: color + '22', color }}
      onClick={() => setOpen(o => !o)}
      title="Click for AI safety analysis"
    >
      <span style={{ ...styles.dot, background: color }} />
      {scoreLabel(score)} ({score.toFixed(2)})
      {open && (
        <span style={styles.tooltip}>
          <strong style={{ display: 'block', marginBottom: 4 }}>AI Safety Analysis</strong>
          {summary && <span style={{ display: 'block', marginBottom: 6 }}>{summary}</span>}
          {categories.length > 0 && (
            <span style={{ display: 'block', color: '#94a3b8' }}>
              Categories: {categories.join(', ')}
            </span>
          )}
        </span>
      )}
    </span>
  )
}
