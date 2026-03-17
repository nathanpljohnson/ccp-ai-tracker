import React, { useCallback, useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { exportUrl, fetchStatements, fetchStats, fetchSpeakers, fetchTags, Filters } from '../api/client'
import { FilterSidebar } from '../components/FilterSidebar'
import { StatementTable } from '../components/StatementTable'

function useDebounce<T>(value: T, delay: number): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(t)
  }, [value, delay])
  return debounced
}

function DistChart({ dist }: { dist: Record<string, number> }) {
  const max = Math.max(...Object.values(dist), 1)
  const COLORS: Record<string, string> = {
    '0.0–0.2': '#22c55e', '0.2–0.4': '#84cc16',
    '0.4–0.6': '#eab308', '0.6–0.8': '#f97316', '0.8–1.0': '#ef4444',
  }
  return (
    <div className="dist-chart">
      {Object.entries(dist).map(([label, count]) => (
        <div key={label} className="dist-row">
          <span className="dist-label">{label}</span>
          <div className="dist-bar-bg">
            <div
              className="dist-bar"
              style={{ width: `${(count / max) * 100}%`, background: COLORS[label] || '#3b82f6' }}
            />
          </div>
          <span className="dist-count">{count}</span>
        </div>
      ))}
    </div>
  )
}

function StatSkeleton() {
  return (
    <div className="stat-row">
      {[1,2,3,4].map(i => <div key={i} className="stat-card skeleton skeleton-card" />)}
    </div>
  )
}

function TableSkeleton() {
  return (
    <div>
      {Array.from({ length: 8 }).map((_, i) => (
        <div key={i} className="skeleton skeleton-row" style={{ marginBottom: 2 }} />
      ))}
    </div>
  )
}

export function Home() {
  const [filters, setFilters] = useState<Filters>({
    page: 1, page_size: 25, sort_by: 'date', sort_dir: 'desc',
  })
  const [searchInput, setSearchInput] = useState('')
  const debouncedSearch = useDebounce(searchInput, 350)

  // Apply debounced search to filters
  useEffect(() => {
    setFilters(f => ({ ...f, search: debouncedSearch || undefined, page: 1 }))
  }, [debouncedSearch])

  const { data: statementsPage, isLoading: loadingStmts } = useQuery({
    queryKey: ['statements', filters],
    queryFn: () => fetchStatements(filters),
    placeholderData: (prev) => prev,
  })

  const { data: stats, isLoading: loadingStats } = useQuery({
    queryKey: ['stats'],
    queryFn: fetchStats,
    staleTime: 60_000,
  })

  const { data: speakers = [] } = useQuery({
    queryKey: ['speakers'],
    queryFn: fetchSpeakers,
    staleTime: 120_000,
  })

  const { data: tags = [] } = useQuery({
    queryKey: ['tags'],
    queryFn: fetchTags,
    staleTime: 120_000,
  })

  function updateFilters(partial: Partial<Filters>) {
    setFilters(f => ({ ...f, ...partial, page: 1 }))
  }

  function handleSort(col: string) {
    setFilters(f => ({
      ...f,
      sort_by: col,
      sort_dir: f.sort_by === col && f.sort_dir === 'desc' ? 'asc' : 'desc',
    }))
  }

  return (
    <div className="page">
      <div className="header">
        <div className="header-left">
          <h1>CCP AI Statements Tracker</h1>
          <p>AI-related statements by CCP leaders and Chinese state sources, scored for AI safety relevance</p>
        </div>
        <div className="header-actions">
          <a
            className="btn btn-ghost btn-sm"
            href={exportUrl(filters, 'csv')}
            download
            title="Export current view as CSV"
          >
            ↓ CSV
          </a>
          <a
            className="btn btn-ghost btn-sm"
            href={exportUrl(filters, 'json')}
            download
            title="Export current view as JSON"
          >
            ↓ JSON
          </a>
        </div>
      </div>

      {loadingStats ? <StatSkeleton /> : stats && (
        <div className="stat-row">
          <div className="stat-card">
            <div className="stat-num">{stats.total_statements.toLocaleString()}</div>
            <div className="stat-label">Total statements</div>
          </div>
          <div className="stat-card">
            <div className="stat-num">{stats.tagged_statements.toLocaleString()}</div>
            <div className="stat-label">AI-tagged</div>
          </div>
          {stats.avg_safety_score != null && (
            <div className="stat-card accent">
              <div className="stat-num orange">{stats.avg_safety_score.toFixed(2)}</div>
              <div className="stat-label">Avg safety score</div>
            </div>
          )}
          <div className="stat-card">
            <div className="stat-num green">{stats.recent_7d}</div>
            <div className="stat-label">Added last 7d</div>
          </div>
          {stats.top_speakers[0] && (
            <div className="stat-card" style={{ flexGrow: 2 }}>
              <div className="stat-num" style={{ fontSize: '1rem', color: 'var(--text)' }}>{stats.top_speakers[0].speaker}</div>
              <div className="stat-label">Most statements ({stats.top_speakers[0].count})</div>
            </div>
          )}
          {Object.keys(stats.safety_score_distribution).length > 0 && (
            <div className="stat-card" style={{ flexGrow: 3 }}>
              <div className="stat-label" style={{ marginBottom: 8 }}>Safety score distribution</div>
              <DistChart dist={stats.safety_score_distribution} />
            </div>
          )}
        </div>
      )}

      <div className="body-layout">
        <FilterSidebar
          filters={filters}
          speakers={speakers}
          tags={tags}
          onChange={updateFilters}
        />

        <div className="main-col">
          <div className="search-row">
            <input
              className="search-input"
              placeholder="Search statements, speakers, events, organizations…"
              value={searchInput}
              onChange={e => setSearchInput(e.target.value)}
            />
            {searchInput && (
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => { setSearchInput(''); updateFilters({ search: undefined }) }}
              >
                ✕
              </button>
            )}
          </div>

          <div className="result-info">
            <span>
              {statementsPage
                ? `${statementsPage.total.toLocaleString()} statement${statementsPage.total !== 1 ? 's' : ''} found`
                : 'Loading…'}
            </span>
          </div>

          {loadingStmts && !statementsPage ? (
            <TableSkeleton />
          ) : statementsPage ? (
            <StatementTable
              statements={statementsPage.items}
              total={statementsPage.total}
              page={filters.page || 1}
              pageSize={filters.page_size || 25}
              onPage={p => setFilters(f => ({ ...f, page: p }))}
              sortBy={filters.sort_by || 'date'}
              sortDir={filters.sort_dir || 'desc'}
              onSort={handleSort}
            />
          ) : null}
        </div>
      </div>
    </div>
  )
}
