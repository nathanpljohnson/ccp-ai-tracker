import React from 'react'
import { Filters } from '../api/client'

interface Props {
  filters: Filters
  speakers: string[]
  tags: string[]
  onChange: (f: Partial<Filters>) => void
}

const s: Record<string, React.CSSProperties> = {
  sidebar: {
    width: 240,
    flexShrink: 0,
    background: '#161b27',
    border: '1px solid #1e2a3a',
    borderRadius: 8,
    padding: 16,
    height: 'fit-content',
  },
  section: { marginBottom: 20 },
  label: { display: 'block', fontSize: 11, textTransform: 'uppercase', color: '#64748b', marginBottom: 6, letterSpacing: 1 },
  input: {
    width: '100%',
    background: '#0f1623',
    border: '1px solid #1e2a3a',
    borderRadius: 4,
    color: '#e2e8f0',
    padding: '4px 8px',
    fontSize: 13,
  },
  checkRow: { display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4, fontSize: 13, cursor: 'pointer' },
  range: { width: '100%', accentColor: '#3b82f6' },
  h3: { fontSize: 14, fontWeight: 700, marginBottom: 16, color: '#94a3b8' },
  clearBtn: {
    width: '100%',
    marginTop: 8,
    padding: '6px 0',
    background: '#1e2a3a',
    border: '1px solid #334155',
    borderRadius: 4,
    color: '#94a3b8',
    cursor: 'pointer',
    fontSize: 12,
  },
}

export function FilterSidebar({ filters, speakers, tags, onChange }: Props) {
  const selectedSpeakers = filters.speaker || []
  const selectedTags = filters.tags || []

  function toggleSpeaker(sp: string) {
    const next = selectedSpeakers.includes(sp)
      ? selectedSpeakers.filter(s => s !== sp)
      : [...selectedSpeakers, sp]
    onChange({ speaker: next })
  }

  function toggleTag(tag: string) {
    const next = selectedTags.includes(tag)
      ? selectedTags.filter(t => t !== tag)
      : [...selectedTags, tag]
    onChange({ tags: next })
  }

  return (
    <aside style={s.sidebar}>
      <h3 style={s.h3}>Filters</h3>

      <div style={s.section}>
        <label style={s.label}>Date range</label>
        <input
          type="date"
          style={{ ...s.input, marginBottom: 4 }}
          value={filters.date_from || ''}
          onChange={e => onChange({ date_from: e.target.value })}
        />
        <input
          type="date"
          style={s.input}
          value={filters.date_to || ''}
          onChange={e => onChange({ date_to: e.target.value })}
        />
      </div>

      <div style={s.section}>
        <label style={s.label}>
          Min safety score: {filters.min_safety_score?.toFixed(1) ?? '0.0'}
        </label>
        <input
          type="range"
          min={0} max={1} step={0.1}
          style={s.range}
          value={filters.min_safety_score ?? 0}
          onChange={e => onChange({ min_safety_score: parseFloat(e.target.value) })}
        />
      </div>

      <div style={s.section}>
        <label style={s.label}>Tagged only</label>
        <label style={s.checkRow}>
          <input
            type="checkbox"
            checked={!!filters.tagged_only}
            onChange={e => onChange({ tagged_only: e.target.checked })}
          />
          Show only AI-tagged
        </label>
      </div>

      {speakers.length > 0 && (
        <div style={s.section}>
          <label style={s.label}>Speaker</label>
          {speakers.slice(0, 20).map(sp => (
            <label key={sp} style={s.checkRow}>
              <input
                type="checkbox"
                checked={selectedSpeakers.includes(sp)}
                onChange={() => toggleSpeaker(sp)}
              />
              {sp}
            </label>
          ))}
        </div>
      )}

      {tags.length > 0 && (
        <div style={s.section}>
          <label style={s.label}>Topics</label>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 4 }}>
            {tags.map(tag => (
              <button
                key={tag}
                onClick={() => toggleTag(tag)}
                style={{
                  padding: '2px 8px',
                  borderRadius: 12,
                  fontSize: 11,
                  cursor: 'pointer',
                  border: '1px solid',
                  borderColor: selectedTags.includes(tag) ? '#3b82f6' : '#334155',
                  background: selectedTags.includes(tag) ? '#1d4ed8' : 'transparent',
                  color: selectedTags.includes(tag) ? '#fff' : '#94a3b8',
                }}
              >
                {tag}
              </button>
            ))}
          </div>
        </div>
      )}

      <button
        style={s.clearBtn}
        onClick={() => onChange({
          speaker: [],
          tags: [],
          date_from: '',
          date_to: '',
          min_safety_score: 0,
          tagged_only: false,
        })}
      >
        Clear all filters
      </button>
    </aside>
  )
}
