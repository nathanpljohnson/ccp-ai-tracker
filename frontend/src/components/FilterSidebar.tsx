import React, { useState } from 'react'
import { Filters, SpeakerCount, TagCount } from '../api/client'

interface Props {
  filters: Filters
  speakers: SpeakerCount[]
  tags: TagCount[]
  onChange: (f: Partial<Filters>) => void
}

export function FilterSidebar({ filters, speakers, tags, onChange }: Props) {
  const [speakerSearch, setSpeakerSearch] = useState('')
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

  const filteredSpeakers = speakers.filter(s =>
    !speakerSearch || s.speaker.toLowerCase().includes(speakerSearch.toLowerCase())
  )

  const hasFilters =
    selectedSpeakers.length > 0 ||
    selectedTags.length > 0 ||
    !!filters.date_from ||
    !!filters.date_to ||
    (!!filters.min_safety_score && filters.min_safety_score > 0) ||
    !!filters.tagged_only

  return (
    <aside className="sidebar">
      <h3>
        Filters{' '}
        {hasFilters && <span style={{ color: '#3b82f6', fontSize: '.72rem' }}>●</span>}
      </h3>

      <div className="filter-section">
        <label className="filter-label">Date range</label>
        <input
          type="date"
          className="filter-input"
          value={filters.date_from || ''}
          onChange={e => onChange({ date_from: e.target.value || undefined })}
        />
        <input
          type="date"
          className="filter-input"
          value={filters.date_to || ''}
          onChange={e => onChange({ date_to: e.target.value || undefined })}
        />
      </div>

      <div className="filter-section">
        <label className="filter-label">
          Min safety score:{' '}
          <strong style={{ color: '#e2e8f0' }}>{(filters.min_safety_score ?? 0).toFixed(1)}</strong>
        </label>
        <div className="range-wrap">
          <input
            type="range" min={0} max={1} step={0.1}
            value={filters.min_safety_score ?? 0}
            onChange={e => {
              const v = parseFloat(e.target.value)
              onChange({ min_safety_score: v > 0 ? v : undefined })
            }}
          />
        </div>
        <div className="range-val">0.0 = any &nbsp;·&nbsp; 1.0 = critical only</div>
      </div>

      <div className="filter-section">
        <label className="check-row">
          <input
            type="checkbox"
            checked={!!filters.tagged_only}
            onChange={e => onChange({ tagged_only: e.target.checked || undefined })}
          />
          AI-tagged only
        </label>
      </div>

      {speakers.length > 0 && (
        <div className="filter-section">
          <label className="filter-label">
            Speaker
            {selectedSpeakers.length > 0 && (
              <span style={{ color: '#3b82f6', marginLeft: 6 }}>({selectedSpeakers.length})</span>
            )}
          </label>
          {speakers.length > 6 && (
            <input
              className="filter-input"
              placeholder="Search speakers…"
              value={speakerSearch}
              onChange={e => setSpeakerSearch(e.target.value)}
              style={{ marginBottom: 6 }}
            />
          )}
          <div style={{ maxHeight: 200, overflowY: 'auto' }}>
            {filteredSpeakers.map(({ speaker, count }) => (
              <label key={speaker} className="check-row">
                <input
                  type="checkbox"
                  checked={selectedSpeakers.includes(speaker)}
                  onChange={() => toggleSpeaker(speaker)}
                />
                <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {speaker}
                </span>
                <span style={{ color: 'var(--text-dim)', fontSize: '.7rem', flexShrink: 0 }}>{count}</span>
              </label>
            ))}
          </div>
        </div>
      )}

      {tags.length > 0 && (
        <div className="filter-section">
          <label className="filter-label">Topics</label>
          <div className="tag-cloud">
            {tags.slice(0, 30).map(({ tag }) => (
              <button
                key={tag}
                className={`tag-pill${selectedTags.includes(tag) ? ' active' : ''}`}
                onClick={() => toggleTag(tag)}
              >
                {tag}
              </button>
            ))}
          </div>
        </div>
      )}

      <button
        className="btn-clear"
        onClick={() => onChange({
          speaker: [], tags: [], date_from: undefined, date_to: undefined,
          min_safety_score: undefined, tagged_only: undefined,
        })}
      >
        Clear all filters
      </button>
    </aside>
  )
}
