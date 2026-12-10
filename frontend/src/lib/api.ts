export type PrivatePolicy = {
  insurer_name: string
  product_name: string
  sum_insured_inr: number
  senior_copay_pct?: number
  room_rent_cap_inr?: number | null
  room_rent_pct_si?: number | null
  ped_waiting_months?: number
  ped_months_elapsed?: number
  is_super_topup?: boolean
  deductible_inr?: number
  is_corporate_retiree?: boolean
  zero_copay?: boolean
}

export type OptimizePayload = {
  age_years: number
  state_code: string
  district?: string
  ration_category: string
  exclusion_type: string
  welfare_flags?: string[]
  secc_eligible?: boolean
  has_pmjay?: boolean
  ailment_query: string
  estimated_bill_inr?: number | null
  room_rent_per_day?: number
  hospital_empanelled?: boolean
  private_policies?: PrivatePolicy[]
  session_id?: string | null
}

export type Pathway = {
  pathway: string
  title: string
  summary: string
  total_bill_inr: number
  govt_payout_inr: number
  private_payout_inr: number
  patient_oop_inr: number
  line_items: { label: string; amount_inr: number; meta?: Record<string, unknown> }[]
  steps: string[]
  hospitals: Record<string, unknown>[]
  warnings: string[]
  blocked?: boolean
  block_reason?: string | null
}

export type OptimizeResult = {
  ailment_query: string
  matched_package: Record<string, unknown> | null
  eligibility: Record<string, unknown>
  pathway_a: Pathway
  pathway_b: Pathway
  recommended: string
  veto_messages: string[]
}

export type WalkthroughPayload = {
  age_years: number
  state_code: string
  district?: string
  gender?: string
  ration_category: string
  exclusion_type: string
  has_pmjay?: boolean
  has_abha?: boolean
  secc_eligible?: boolean
  welfare_flags?: string[]
  private_policies?: PrivatePolicy[]
  document_extractions?: Record<string, unknown>[]
}

export type DashboardMetrics = {
  national_reference: Record<string, unknown>
  platform_live: {
    hbp_packages: number
    specialties_mapped: number
    hospitals_in_directory: number
    hospitals_public: number
    hospitals_private: number
    hospitals_nabh: number
    states_in_directory: number
    state_codes: string[]
    cis_products: number
    updated_at: string
  }
  highlights: { id: string; label: string; value: string; hint: string }[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  })
  if (!res.ok) {
    const detail = await res.text()
    throw new Error(detail || res.statusText)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string; db?: Record<string, unknown> }>('/api/health'),
  dbStatus: () => request<Record<string, unknown>>('/api/db/status'),
  metrics: () => request<DashboardMetrics>('/api/metrics/dashboard'),
  runScrapers: (state = 'MH') =>
    request<Record<string, unknown>>(`/api/scrapers/run?state_code=${state}`, { method: 'POST' }),
  seedAllStates: () =>
    request<Record<string, unknown>>('/api/scrapers/seed-all-states', { method: 'POST' }),
  states: () =>
    request<{ count: number; items: { code: string; name: string; scheme: string | null }[] }>(
      '/api/states',
    ),
  packages: (q?: string) =>
    request<{ count: number; items: Record<string, unknown>[] }>(
      `/api/packages${q ? `?q=${encodeURIComponent(q)}` : ''}`,
    ),
  hospitals: (
    state = 'ALL',
    specialty?: string,
    opts?: { q?: string; hospital_type?: string; nabh_only?: boolean; limit?: number },
  ) => {
    const params = new URLSearchParams({ state_code: state })
    if (specialty) params.set('specialty', specialty)
    if (opts?.q) params.set('q', opts.q)
    if (opts?.hospital_type) params.set('hospital_type', opts.hospital_type)
    if (opts?.nabh_only) params.set('nabh_only', 'true')
    if (opts?.limit) params.set('limit', String(opts.limit))
    return request<{ count: number; items: Record<string, unknown>[]; note?: string }>(
      `/api/hospitals?${params}`,
    )
  },
  cis: () => request<{ count: number; items: Record<string, unknown>[] }>('/api/policies/cis'),
  walkthrough: (body: WalkthroughPayload) =>
    request<{
      session_id: string
      profile: Record<string, unknown>
      eligibility: Record<string, unknown>
      next_steps: string[]
    }>('/api/auth/walkthrough', { method: 'POST', body: JSON.stringify(body) }),
  ocrStatus: () =>
    request<{ engine: string; available: boolean; detail?: string; lang?: string }>(
      '/api/auth/ocr/status',
    ),
  ocr: (body: {
    document_type: string
    file_base64: string
    filename: string
    mime_type: string
  }) => request<Record<string, unknown>>('/api/auth/ocr', { method: 'POST', body: JSON.stringify(body) }),
  getSession: (id: string) =>
    request<{
      session_id: string
      profile: Record<string, unknown>
      eligibility: Record<string, unknown>
      private_policies: PrivatePolicy[]
    }>(`/api/auth/session/${id}`),
  getPolicies: (sessionId: string) =>
    request<{ count: number; items: PrivatePolicy[] }>(`/api/session/${sessionId}/policies`),
  addPolicy: (sessionId: string, policy: PrivatePolicy) =>
    request<{ count: number; items: PrivatePolicy[] }>(`/api/session/${sessionId}/policies`, {
      method: 'POST',
      body: JSON.stringify(policy),
    }),
  deletePolicy: (sessionId: string, index: number) =>
    request<{ count: number; items: PrivatePolicy[] }>(`/api/session/${sessionId}/policies/${index}`, {
      method: 'DELETE',
    }),
  optimize: (body: OptimizePayload) =>
    request<OptimizeResult>('/api/optimize', { method: 'POST', body: JSON.stringify(body) }),
}

export function inr(n: number) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(n)
}

export function saveSessionLocal(sessionId: string, profile: Record<string, unknown>) {
  sessionStorage.setItem('vs_session', sessionId)
  sessionStorage.setItem('vs_profile', JSON.stringify(profile))
}

export function readSessionLocal(): { sessionId: string | null; profile: Record<string, unknown> | null } {
  const sessionId = sessionStorage.getItem('vs_session')
  const raw = sessionStorage.getItem('vs_profile')
  let profile: Record<string, unknown> | null = null
  if (raw) {
    try {
      profile = JSON.parse(raw) as Record<string, unknown>
    } catch {
      profile = null
    }
  }
  return { sessionId, profile }
}
