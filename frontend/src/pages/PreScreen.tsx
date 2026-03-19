import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '@/lib/api'
import {
  CheckCircle, AlertTriangle, XCircle, HelpCircle,
  ChevronRight, ChevronLeft, FileCheck, ExternalLink
} from 'lucide-react'

const ANNEX_III_DOMAINS = [
  { id: 'biometric', label: 'Biometrinen tunnistus (Annex III §1)', example: 'Kasvontunnistus, sormenjälki, iirisskannaus' },
  { id: 'infrastructure', label: 'Kriittinen infrastruktuuri (Annex III §2)', example: 'Sähkö, vesi, liikenne, tietoturva' },
  { id: 'education', label: 'Koulutus (Annex III §3)', example: 'Opiskelijavalinta, suorituksen arviointi' },
  { id: 'employment', label: 'Työllisyys ja HR (Annex III §4)', example: 'Rekrytointi, irtisanominen, palkka-arviointi' },
  { id: 'essential_services', label: 'Olennaiset palvelut / sosiaaliturva (Annex III §5)', example: 'Luottoluokitus, sosiaalietuudet, terveydenhuolto' },
  { id: 'law_enforcement', label: 'Lainvalvonta (Annex III §6)', example: 'Rikoksen ennustaminen, profilointi' },
  { id: 'migration', label: 'Maahanmuutto ja raja (Annex III §7)', example: 'Viisumit, oleskeluluvat, rajaturvallisuus' },
  { id: 'justice', label: 'Oikeuslaitos (Annex III §8)', example: 'Oikeudellisten päätösten tuki' },
]

interface PrescreenResult {
  is_ai: boolean
  is_ai_note: string
  risk_level: string
  risk_level_fi: string
  fria_required: boolean
  fria_required_reason: string
  reporting_required: boolean
  reporting_note: string
  next_steps: string[]
  applicable_articles: string[]
  matched_domains: string[]
  confidence: number
}

function RiskBadge({ level, label }: { level: string; label: string }) {
  const colors: Record<string, string> = {
    prohibited: 'bg-red-100 text-red-800 border-red-300',
    high: 'bg-orange-100 text-orange-800 border-orange-300',
    limited: 'bg-yellow-100 text-yellow-800 border-yellow-300',
    minimal: 'bg-green-100 text-green-800 border-green-300',
  }
  const icons: Record<string, React.ReactNode> = {
    prohibited: <XCircle className="h-4 w-4" />,
    high: <AlertTriangle className="h-4 w-4" />,
    limited: <HelpCircle className="h-4 w-4" />,
    minimal: <CheckCircle className="h-4 w-4" />,
  }
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm font-medium ${colors[level] ?? 'bg-gray-100 text-gray-700 border-gray-300'}`}>
      {icons[level]}
      {label}
    </span>
  )
}

export default function PreScreen() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const [step, setStep] = useState(0)
  const [isAiSystem, setIsAiSystem] = useState<'yes' | 'no' | 'unsure' | ''>('')
  const [isPublicAuthority, setIsPublicAuthority] = useState<boolean | null>(null)
  const [selectedDomains, setSelectedDomains] = useState<string[]>([])
  const [systemName, setSystemName] = useState('')
  const [systemDesc, setSystemDesc] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<PrescreenResult | null>(null)
  const [error, setError] = useState('')

  const totalSteps = 4
  const progress = ((step + 1) / totalSteps) * 100

  function toggleDomain(id: string) {
    setSelectedDomains((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]
    )
  }

  async function runPrescreen() {
    setLoading(true)
    setError('')
    try {
      const response = await api.post<PrescreenResult>('/api/risk/prescreen', {
        is_ai_system: isAiSystem || 'unsure',
        is_public_authority: isPublicAuthority ?? false,
        annex_iii_domains: selectedDomains,
        system_name: systemName,
        system_description: systemDesc,
        system_department: '',
      })
      setResult(response.data)
      setStep(4)
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e.message ?? 'Tuntematon virhe')
    } finally {
      setLoading(false)
    }
  }

  const canNext0 = step === 0 ? isAiSystem !== '' : true
  const canNext1 = step === 1 ? isPublicAuthority !== null : true

  function nextStep() {
    if (step === 3) {
      runPrescreen()
    } else {
      setStep((s) => Math.min(3, s + 1))
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">{t('prescreen.title')}</h1>
        <p className="text-sm text-muted-foreground">{t('prescreen.subtitle')}</p>
      </div>

      {/* Progress */}
      {step < 4 && (
        <div className="space-y-1">
          <div className="h-2 rounded-full bg-gray-100">
            <div
              className="h-2 rounded-full bg-primary transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-right text-xs text-muted-foreground">
            {t('prescreen.question', { current: step + 1, total: totalSteps })}
          </p>
        </div>
      )}

      {/* Kysymys 0 — Onko tekoäly? */}
      {step === 0 && (
        <div className="space-y-4 rounded-lg border p-6">
          <div>
            <h2 className="text-lg font-semibold">{t('prescreen.q0_title')}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{t('prescreen.q0_desc')}</p>
          </div>
          <div className="space-y-3">
            {([
              { value: 'yes', label: t('prescreen.q0_yes'), icon: <CheckCircle className="h-5 w-5 text-green-600" /> },
              { value: 'no', label: t('prescreen.q0_no'), icon: <XCircle className="h-5 w-5 text-gray-400" /> },
              { value: 'unsure', label: t('prescreen.q0_unsure'), icon: <HelpCircle className="h-5 w-5 text-yellow-500" /> },
            ] as const).map(({ value, label, icon }) => (
              <button
                key={value}
                type="button"
                onClick={() => setIsAiSystem(value)}
                className={`flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left text-sm transition-all ${
                  isAiSystem === value
                    ? 'border-primary bg-primary/5 font-medium'
                    : 'hover:bg-accent'
                }`}
              >
                {icon}
                {label}
              </button>
            ))}
          </div>

          {isAiSystem === 'no' && (
            <div className="rounded-md bg-gray-50 p-3 text-sm text-muted-foreground">
              {t('prescreen.q0_no_note')}
            </div>
          )}
        </div>
      )}

      {/* Kysymys 1 — Julkisoikeudellinen toimija? */}
      {step === 1 && (
        <div className="space-y-4 rounded-lg border p-6">
          <div>
            <h2 className="text-lg font-semibold">{t('prescreen.q1_title')}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{t('prescreen.q1_desc')}</p>
          </div>
          <div className="space-y-3">
            <button
              type="button"
              onClick={() => setIsPublicAuthority(true)}
              className={`flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left text-sm transition-all ${
                isPublicAuthority === true ? 'border-primary bg-primary/5 font-medium' : 'hover:bg-accent'
              }`}
            >
              <CheckCircle className={`h-5 w-5 ${isPublicAuthority === true ? 'text-primary' : 'text-gray-400'}`} />
              {t('prescreen.q1_yes')}
            </button>
            <button
              type="button"
              onClick={() => setIsPublicAuthority(false)}
              className={`flex w-full items-center gap-3 rounded-lg border px-4 py-3 text-left text-sm transition-all ${
                isPublicAuthority === false ? 'border-primary bg-primary/5 font-medium' : 'hover:bg-accent'
              }`}
            >
              <XCircle className={`h-5 w-5 ${isPublicAuthority === false ? 'text-primary' : 'text-gray-400'}`} />
              {t('prescreen.q1_no')}
            </button>
          </div>
        </div>
      )}

      {/* Kysymys 2 — Annex III */}
      {step === 2 && (
        <div className="space-y-4 rounded-lg border p-6">
          <div>
            <h2 className="text-lg font-semibold">{t('prescreen.q2_title')}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{t('prescreen.q2_desc')}</p>
          </div>
          <div className="space-y-2">
            {ANNEX_III_DOMAINS.map((domain) => (
              <button
                key={domain.id}
                type="button"
                onClick={() => toggleDomain(domain.id)}
                className={`flex w-full flex-col rounded-lg border px-4 py-3 text-left text-sm transition-all ${
                  selectedDomains.includes(domain.id)
                    ? 'border-orange-400 bg-orange-50'
                    : 'hover:bg-accent'
                }`}
              >
                <span className={`font-medium ${selectedDomains.includes(domain.id) ? 'text-orange-800' : ''}`}>
                  {selectedDomains.includes(domain.id) ? '☑ ' : '☐ '}
                  {domain.label}
                </span>
                <span className="text-xs text-muted-foreground">{domain.example}</span>
              </button>
            ))}
          </div>
          {selectedDomains.length === 0 && (
            <p className="text-xs text-muted-foreground">{t('prescreen.q2_no_domain')}</p>
          )}
        </div>
      )}

      {/* Kysymys 3 — Järjestelmän tiedot */}
      {step === 3 && (
        <div className="space-y-4 rounded-lg border p-6">
          <div>
            <h2 className="text-lg font-semibold">{t('prescreen.q3_title')}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{t('prescreen.q3_desc')}</p>
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('prescreen.q3_name')}</label>
            <input
              value={systemName}
              onChange={(e) => setSystemName(e.target.value)}
              placeholder="esim. Varhaiskasvatuksen hakujärjestelmä"
              className="w-full rounded-md border px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('prescreen.q3_desc_label')}</label>
            <textarea
              value={systemDesc}
              onChange={(e) => setSystemDesc(e.target.value)}
              rows={4}
              placeholder="Kuvaile järjestelmän toiminta, käyttötarkoitus ja ketä se koskee..."
              className="w-full rounded-md border px-3 py-2 text-sm"
            />
          </div>
        </div>
      )}

      {/* Tulokset */}
      {step === 4 && result && (
        <div className="space-y-4">
          <div className="rounded-lg border p-6 space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <h2 className="text-lg font-semibold">{t('prescreen.result_title')}</h2>
              <RiskBadge level={result.risk_level} label={result.risk_level_fi} />
            </div>

            <div className={`rounded-md p-3 text-sm ${result.is_ai ? 'bg-blue-50 text-blue-800' : 'bg-gray-50 text-gray-700'}`}>
              <span className="font-medium">{t('prescreen.ai_definition')}</span>
              {result.is_ai_note}
            </div>

            <div className={`rounded-md border p-4 ${result.fria_required ? 'border-orange-300 bg-orange-50' : 'border-gray-200 bg-gray-50'}`}>
              <div className="flex items-center gap-2">
                {result.fria_required ? (
                  <AlertTriangle className="h-5 w-5 text-orange-600" />
                ) : (
                  <CheckCircle className="h-5 w-5 text-green-600" />
                )}
                <span className="font-semibold text-sm">
                  {result.fria_required ? t('prescreen.fria_required') : t('prescreen.fria_not_required')}
                </span>
              </div>
              <p className="mt-2 text-sm text-muted-foreground">{result.fria_required_reason}</p>
            </div>

            {result.reporting_required && (
              <div className="rounded-md border border-red-200 bg-red-50 p-3 text-sm">
                <span className="font-medium text-red-800">{t('prescreen.reporting')}</span>
                <span className="text-red-700">{result.reporting_note}</span>
              </div>
            )}

            {result.applicable_articles.length > 0 && (
              <div className="flex flex-wrap gap-2">
                {result.applicable_articles.map((art) => (
                  <span key={art} className="rounded bg-primary/10 px-2 py-0.5 text-xs font-medium text-primary">
                    {art}
                  </span>
                ))}
              </div>
            )}
          </div>

          {result.next_steps.length > 0 && (
            <div className="rounded-lg border p-5 space-y-3">
              <h3 className="font-semibold">{t('prescreen.next_steps')}</h3>
              <ol className="space-y-2">
                {result.next_steps.map((step, i) => (
                  <li key={i} className="flex items-start gap-3 text-sm">
                    <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-medium text-primary">
                      {i + 1}
                    </span>
                    {step}
                  </li>
                ))}
              </ol>
            </div>
          )}

          <p className="text-xs text-muted-foreground text-right">
            {t('prescreen.confidence_note', { pct: Math.round(result.confidence * 100) })}
          </p>

          <div className="flex flex-wrap gap-3">
            {result.fria_required && (
              <button
                type="button"
                onClick={() => navigate('/fria/new')}
                className="inline-flex items-center gap-2 rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground hover:opacity-90"
              >
                <FileCheck className="h-4 w-4" />
                {t('prescreen.start_fria')}
              </button>
            )}
            <button
              type="button"
              onClick={() => { setStep(0); setResult(null); setIsAiSystem(''); setIsPublicAuthority(null); setSelectedDomains([]) }}
              className="rounded-md border px-4 py-2.5 text-sm hover:bg-accent"
            >
              {t('prescreen.new_prescreen')}
            </button>
            <button
              type="button"
              onClick={() => navigate('/fria')}
              className="rounded-md border px-4 py-2.5 text-sm hover:bg-accent"
            >
              {t('prescreen.fria_list')}
            </button>
          </div>
        </div>
      )}

      {/* Virhe */}
      {error && (
        <div className="rounded-md bg-red-50 border border-red-200 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Navigointi */}
      {step < 4 && (
        <div className="flex justify-between">
          <button
            type="button"
            onClick={() => setStep((s) => Math.max(0, s - 1))}
            disabled={step === 0}
            className="inline-flex items-center gap-1 rounded-md border px-4 py-2 text-sm hover:bg-accent disabled:opacity-30"
          >
            <ChevronLeft className="h-4 w-4" /> {t('common.previous')}
          </button>

          <button
            type="button"
            onClick={nextStep}
            disabled={(step === 0 && !canNext0) || (step === 1 && !canNext1) || loading}
            className="inline-flex items-center gap-1 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
          >
            {step === 3 ? (
              loading ? t('prescreen.analyzing') : t('prescreen.analyze')
            ) : (
              <>{t('common.next')} <ChevronRight className="h-4 w-4" /></>
            )}
          </button>
        </div>
      )}
    </div>
  )
}
