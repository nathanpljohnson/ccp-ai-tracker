import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchStatements, fetchStats, fetchSpeakers, fetchTags, Filters } from '../api/client'
import { FilterSidebar } from '../components/FilterSidebar'
import { StatementTable } from '../components/StatementTable'

const s: Record<string, React.CSSProperties> = {
  page: { maxWidth: 1400, margin: '0 auto', padding: '24px 16px' },
  header: { marginBottom: 24 },
  h1: { fontSize: 22, fontWeight: 700, color: '#e2e8f0', marginBottom: 4 },
  subtitle: { fontSize: 13, color: '#475569' },
  statsRow: {
    display: 'flex',
    gap: 12,
    marginBottom: 24,
    flexWrap: 'wrap',
  },
  statCard: {
    background: '#161b27',
    border: '1px solid #1e2a3a',
    borderRadius: 8,
    padding: '12px 20px',
    minWidth: 140,
  },
  statNum: { fontSize: 24, fontWeight: 700, color: '#3b82f6' },
  statLabel: { fontSize: 11, color: '#475569', textTransform: 'uppercase', letterSpacing: 1 },
  body: { display: 'flex', gap: 20, alignItems: 'flex-start' },
  main: { flex: 1, minWidth: 0 },
  searchRow: { display: 'flex', gap: 8, marginBottom: 16 },
  searchInput: {
    flex: 1,
    background: '#161b27',
    border: '1px solid #1e2a3a',
    borderRadius: 6,
    color: '#e2e8f0',
    padding: '8px 14px',
    fontSize: 14,
    outline: 'none',
  },
  resultInfo: { fontSize: 12, color: '#475569', marginBottom: 10 },
}

export function Home() {
  const [filters, setFilters] = useState<Filters>({ page: 1, page_size: 25, sort_by: 'date', sort_dir: 'desc' })
  const [searchInput, setSearchInput] = useState('')

  const { data: statementsPage, isLoading } = useQuery({
    queryKey: ['statements', filters],
    queryFn: () => fetchStatements(filters),
  })

  const { data: stats } = useQuery({
    queryKey: ['stats'],
    queryFn: fetchStats,
  })

  const { data: speakers = [] } = useQuery({
    queryKey: ['speakers'],
    queryFn: fetchSpeakers,
  })

  const { data: tags = [] } = useQuery({
    queryKey: ['tags'],
    queryFn: fetchTags,
  })

  function updateFilters(partial: Partial<Filters>) {
    setFilters(f => ({ ...f, ...partial, page: 1 }))
  }

  function handleSearch(e: React.FormEvent) {
    e.preventDefault()
    updateFilters({ search: searchInput })
  }

  function handleSort(col: string) {
    setFilters(f => ({
      ...f,
      sort_by: col,
      sort_dir: f.sort_by === col && f.sort_dir === 'desc' ? 'asc' : 'desc',
    }))
  }

  return (
    <div style={s.page}>
      <div style={s.header}>
        <h1 style={s.h1}>CCP AI Statements Tracker</h1>
        <p style={s.subtitle}>
          AI-related statements by CCP leaders and Chinese state sources, analyzed for AI safety relevance
        </p>
      </div>

      {stats && (
        <div style={s.statsRow}>
          <div style={s.statCard}>
            <div style={s.statNum}>{stats.total_statements.toLocaleString()}</div>
            <div style={s.statLabel}>Total statements</div>
          </div>
          <div style={s.statCard}>
            <div style={s.statNum}>{stats.tagged_statements.toLocaleString()}</div>
            <div style={s.statLabel}>AI-tagged</div>
          </div>
          {stats.avg_safety_score != null && (
            <div style={s.statCard}>
              <div style={{ ...s.statNum, color: '#f97316' }}>
                {stats.avg_safety_score.toFixed(2)}
              </div>
              <div style={s.statLabel}>Avg safety score</div>
            </div>
          )}
          {stats.top_speakers[0] && (
            <div style={s.statCard}>
              <div style={{ ...s.statNum, fontSize: 16 }}>{stats.top_speakers[0].speaker}</div>
              <div style={s.statLabel}>Most statements ({stats.top_speakers[0].count})</div>
            </div>
          )}
        </div>
      )}

      <div style={s.body}>
        <FilterSidebar
          filters={filters}
          speakers={speakers}
          tags={tags}
          onChange={updateFilters}
        />

        <div style={s.main}>
          <form style={s.searchRow} onSubmit={handleSearch}>
            <input
              style={s.searchInput}
              placeholder="Search statements, speakers, events..."
              value={searchInput}
              onChange={e => setSearchInput(e.target.value)}
            />
            <button
              type="submit"
              style={{
                padding: '8px 16px',
                background: '#1d4ed8',
                border: 'none',
                borderRadius: 6,
                color: '#fff',
                cursor: 'pointer',
                fontSize: 14,
              }}
            >
              Search
            </button>
          </form>

          {isLoading ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#475569' }}>Loading...</div>
          ) : statementsPage ? (
            <>
              <div style={s.resultInfo}>{statementsPage.total} statements found</div>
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
            </>
          ) : null}
        </div>
      </div>
    </div>
  )
}
