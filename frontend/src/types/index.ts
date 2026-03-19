export interface AiSystem {
  id: string
  org_id: string
  name: string
  description: string
  purpose: string
  department: string
  risk_level: 'prohibited' | 'high' | 'limited' | 'minimal'
  status: 'active' | 'planned' | 'retired'
  data_sources: string[]
  transparency_info: string
  responsible_person: string
  vendor: string
  human_oversight: string
  deployment_date: string
  last_reviewed: string
  legal_basis: string
  impact_assessment: string
  annex_iii_category: string
  transparency_score: number
  plain_summary?: string
  contact_email?: string
  usage_frequency?: string
  usage_volume?: string
  affected_groups?: string[]
  geographic_scope?: string
  created_at: string
  updated_at: string
}

export interface FriaAssessment {
  id: string
  system_id: string | null
  system_name: string
  system_description: string
  assessor: string
  assessment_date: string
  assessment_type: 'manual' | 'heuristic'
  overall_score: number
  overall_risk_level: string
  categories: Record<string, CategoryScore>
  answers: Record<string, Record<string, number>>
  recommendations: string[]
  status: 'draft' | 'completed' | 'approved'
  created_at: string
  updated_at: string
}

export interface CategoryScore {
  /** v2-formaatti */
  title?: string
  /** v1-formaatti */
  name_fi?: string
  score: number
  max_score: number
  risk_level: string
  questions_answered?: number
  questions_total?: number
}

export interface CalendarMilestone {
  date: string
  title: string
  description: string
  articles: string[]
  type: 'deadline' | 'phase' | 'custom'
}

export interface CalendarReminder {
  id: string
  title: string
  description: string
  due_date: string
  articles: string[]
  completed: boolean
}

export interface DashboardStats {
  total_systems: number
  active_systems: number
  risk_distribution: Record<string, number>
  open_fria_count: number
  next_deadline: { date: string; title: string } | null
  warnings: string[]
}

export interface User {
  username: string
  role: 'admin' | 'user'
  email: string
}

export interface RiskClassification {
  risk_level: string
  /** Backendin palauttama selitys (v2: reasoning, v1: description) */
  reasoning: string
  description?: string
  /** Backendin palauttama kenttänimi on matched_keywords */
  matched_keywords: string[]
  keywords_matched?: string[]
  annex_iii_category: string
  confidence: number
  /** Johdetaan frontendissa riskitason perusteella */
  obligations?: string[]
}

export interface OrgSettings {
  name: string
  /** Backendin kentänimi (ei municipality_code) */
  municipality: string
  contact_email: string
  /** Yhteensopivuus vanhan tyypin kanssa */
  municipality_code?: string
  dpo_email?: string
  public_register_enabled?: boolean
  language?: string
}

export interface SystemActivity {
  id: string
  system_id: string
  system_name: string
  action: string
  user: string
  timestamp: string
}

export interface Attachment {
  id: string
  org_id: string
  entity_type: string
  entity_id: string
  filename: string
  original_filename: string
  mime_type: string
  size: number
  uploaded_by: string
  uploaded_at: string
}

export interface EmailNotification {
  id: string
  org_id: string
  recipient: string
  subject: string
  template_type: string
  reference_id: string
  sent_at: string
  status: string
}

export interface EmailStatus {
  smtp_enabled: boolean
  smtp_configured: boolean
  smtp_host: string
  smtp_port: number
  smtp_from: string
}
