import axios from 'axios'
import {
  staticExportUrl,
  staticFetchSpeakers,
  staticFetchStatement,
  staticFetchStatements,
  staticFetchStats,
  staticFetchTags,
} from './staticData'

export const STATIC_DATA = import.meta.env.VITE_STATIC_DATA === '1'

export const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
  timeout: 15_000,
})

export interface Statement {
  id: number
  speaker: string
  role?: string
  organization?: string
  date?: string
  venue_event?: string
  quote_en: string
  quote_zh?: string
  translation_source?: string
  source_url: string
  topic_tags: string[]
  ai_safety_score?: number
  ai_safety_summary?: string
  ai_safety_categories: string[]
  linked_policy_docs: { title: string; url: string }[]
  scraped_at: string
  tagged_at?: string
}

export interface StatementsPage {
  total: number
  page: number
  page_size: number
  items: Statement[]
}

export interface SpeakerCount { speaker: string; count: number }
export interface TagCount     { tag: string; count: number }

export interface SiteStats {
  total_statements: number
  tagged_statements: number
  avg_safety_score?: number
  top_speakers: SpeakerCount[]
  safety_score_distribution: Record<string, number>
  recent_7d: number
}

export interface Filters {
  search?: string
  speaker?: string[]
  date_from?: string
  date_to?: string
  min_safety_score?: number
  max_safety_score?: number
  tags?: string[]
  tagged_only?: boolean
  page?: number
  page_size?: number
  sort_by?: string
  sort_dir?: string
}

export async function fetchStatements(filters: Filters = {}): Promise<StatementsPage> {
  if (STATIC_DATA) return staticFetchStatements(filters)
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([k, v]) => {
    if (v === undefined || v === null || v === '') return
    if (Array.isArray(v)) v.forEach(item => params.append(k, String(item)))
    else params.set(k, String(v))
  })
  const { data } = await api.get<StatementsPage>('/statements', { params })
  return data
}

export async function fetchStatement(id: number): Promise<Statement> {
  if (STATIC_DATA) return staticFetchStatement(id)
  const { data } = await api.get<Statement>(`/statements/${id}`)
  return data
}

export async function fetchStats(): Promise<SiteStats> {
  if (STATIC_DATA) return staticFetchStats()
  const { data } = await api.get<SiteStats>('/stats')
  return data
}

export async function fetchSpeakers(): Promise<SpeakerCount[]> {
  if (STATIC_DATA) return staticFetchSpeakers()
  const { data } = await api.get<SpeakerCount[]>('/speakers')
  return data
}

export async function fetchTags(): Promise<TagCount[]> {
  if (STATIC_DATA) return staticFetchTags()
  const { data } = await api.get<TagCount[]>('/tags')
  return data
}

/** Build an export URL that preserves current filters. Opens directly in browser. */
export function exportUrl(filters: Filters, fmt: 'csv' | 'json'): string {
  if (STATIC_DATA) return staticExportUrl(fmt)
  const params = new URLSearchParams({ fmt })
  Object.entries(filters).forEach(([k, v]) => {
    if (v === undefined || v === null || v === '' || k === 'page' || k === 'page_size' || k === 'sort_by' || k === 'sort_dir') return
    if (Array.isArray(v)) v.forEach(item => params.append(k, String(item)))
    else params.set(k, String(v))
  })
  return `/api/statements/export?${params}`
}
