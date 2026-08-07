import type { Filters, SiteStats, SpeakerCount, Statement, StatementsPage, TagCount } from './client'

let cache: Promise<Statement[]> | null = null

function loadAll(): Promise<Statement[]> {
  if (!cache) {
    cache = fetch(`${import.meta.env.BASE_URL}statements.json`).then(r => {
      if (!r.ok) throw new Error(`Failed to load statements.json (${r.status})`)
      return r.json()
    })
  }
  return cache
}

function matchesSearch(s: Statement, term: string): boolean {
  const t = term.toLowerCase()
  return [s.quote_en, s.quote_zh, s.speaker, s.venue_event, s.organization]
    .some(field => field?.toLowerCase().includes(t))
}

function applyFilters(all: Statement[], f: Filters): Statement[] {
  return all.filter(s => {
    if (f.search && !matchesSearch(s, f.search)) return false
    if (f.speaker?.length && !f.speaker.includes(s.speaker)) return false
    if (f.date_from && (!s.date || s.date < f.date_from)) return false
    if (f.date_to && (!s.date || s.date > f.date_to)) return false
    if (f.min_safety_score !== undefined && (s.ai_safety_score == null || s.ai_safety_score < f.min_safety_score)) return false
    if (f.max_safety_score !== undefined && (s.ai_safety_score == null || s.ai_safety_score > f.max_safety_score)) return false
    if (f.tagged_only && !s.tagged_at) return false
    if (f.tags?.length && !f.tags.every(t => s.topic_tags.includes(t))) return false
    return true
  })
}

function sortStatements(items: Statement[], sortBy: string, sortDir: string): Statement[] {
  const dir = sortDir === 'asc' ? 1 : -1
  const key = (s: Statement): string | number | null => {
    switch (sortBy) {
      case 'speaker': return s.speaker
      case 'ai_safety_score': return s.ai_safety_score ?? null
      case 'scraped_at': return s.scraped_at
      case 'date':
      default: return s.date ?? null
    }
  }
  return [...items].sort((a, b) => {
    const ka = key(a)
    const kb = key(b)
    if (ka == null && kb == null) return 0
    if (ka == null) return 1
    if (kb == null) return -1
    if (ka < kb) return -dir
    if (ka > kb) return dir
    return 0
  })
}

export async function staticFetchStatements(f: Filters = {}): Promise<StatementsPage> {
  const all = await loadAll()
  const filtered = sortStatements(applyFilters(all, f), f.sort_by || 'date', f.sort_dir || 'desc')
  const page = f.page || 1
  const pageSize = f.page_size || 25
  return {
    total: filtered.length,
    page,
    page_size: pageSize,
    items: filtered.slice((page - 1) * pageSize, page * pageSize),
  }
}

export async function staticFetchStatement(id: number): Promise<Statement> {
  const all = await loadAll()
  const found = all.find(s => s.id === id)
  if (!found) throw new Error('Statement not found')
  return found
}

export async function staticFetchSpeakers(): Promise<SpeakerCount[]> {
  const all = await loadAll()
  const counts = new Map<string, number>()
  all.forEach(s => counts.set(s.speaker, (counts.get(s.speaker) || 0) + 1))
  return [...counts.entries()]
    .map(([speaker, count]) => ({ speaker, count }))
    .sort((a, b) => b.count - a.count)
}

export async function staticFetchTags(): Promise<TagCount[]> {
  const all = await loadAll()
  const counts = new Map<string, number>()
  all.forEach(s => s.topic_tags.forEach(t => counts.set(t, (counts.get(t) || 0) + 1)))
  return [...counts.entries()]
    .map(([tag, count]) => ({ tag, count }))
    .sort((a, b) => b.count - a.count)
}

export async function staticFetchStats(): Promise<SiteStats> {
  const all = await loadAll()
  const scored = all.filter(s => s.ai_safety_score != null)
  const avg = scored.length
    ? scored.reduce((sum, s) => sum + (s.ai_safety_score as number), 0) / scored.length
    : undefined

  const distribution: Record<string, number> = {
    '0.0–0.2': 0, '0.2–0.4': 0, '0.4–0.6': 0, '0.6–0.8': 0, '0.8–1.0': 0,
  }
  scored.forEach(s => {
    const v = s.ai_safety_score as number
    if (v < 0.2) distribution['0.0–0.2']++
    else if (v < 0.4) distribution['0.2–0.4']++
    else if (v < 0.6) distribution['0.4–0.6']++
    else if (v < 0.8) distribution['0.6–0.8']++
    else distribution['0.8–1.0']++
  })

  const weekAgo = Date.now() - 7 * 24 * 3600 * 1000
  const speakers = await staticFetchSpeakers()

  return {
    total_statements: all.length,
    tagged_statements: all.filter(s => s.tagged_at).length,
    avg_safety_score: avg !== undefined ? Math.round(avg * 1000) / 1000 : undefined,
    top_speakers: speakers.slice(0, 10),
    safety_score_distribution: distribution,
    recent_7d: all.filter(s => new Date(s.scraped_at + 'Z').getTime() >= weekAgo).length,
  }
}

/** Static snapshots are unfiltered — export links point at the full dataset files. */
export function staticExportUrl(fmt: 'csv' | 'json'): string {
  return `${import.meta.env.BASE_URL}statements.${fmt}`
}
