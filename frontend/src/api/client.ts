import axios from 'axios'

export const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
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

export interface SiteStats {
  total_statements: number
  tagged_statements: number
  avg_safety_score?: number
  top_speakers: { speaker: string; count: number }[]
  safety_score_distribution: Record<string, number>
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
  const params = new URLSearchParams()
  Object.entries(filters).forEach(([k, v]) => {
    if (v === undefined || v === null || v === '') return
    if (Array.isArray(v)) v.forEach(item => params.append(k, item))
    else params.set(k, String(v))
  })
  const { data } = await api.get<StatementsPage>('/statements', { params })
  return data
}

export async function fetchStatement(id: number): Promise<Statement> {
  const { data } = await api.get<Statement>(`/statements/${id}`)
  return data
}

export async function fetchStats(): Promise<SiteStats> {
  const { data } = await api.get<SiteStats>('/stats')
  return data
}

export async function fetchSpeakers(): Promise<string[]> {
  const { data } = await api.get<string[]>('/speakers')
  return data
}

export async function fetchTags(): Promise<string[]> {
  const { data } = await api.get<string[]>('/tags')
  return data
}
