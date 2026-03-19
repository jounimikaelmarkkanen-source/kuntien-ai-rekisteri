import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { riskApi } from '@/lib/api'
import RiskBadge from '@/components/RiskBadge'
import { AlertTriangle, ArrowRight } from 'lucide-react'

const OBLIGATIONS: Record<string, string[]> = {
  high: [
    'Vaatimustenmukaisuusarviointi (Art. 43)',
    'FRIA (Art. 27)',
    'EU-tietokantarekisteröinti (Art. 49)',
    'Riskienhallintajärjestelmä (Art. 9)',
    'Tekninen dokumentaatio (Art. 11)',
  ],
  limited: [
    'Läpinäkyvyysvelvoite (Art. 50)',
    'Ilmoita käyttäjälle tekoälyn käytöstä',
  ],
  prohibited: ['Järjestelmää ei saa käyttää (Art. 5)'],
  minimal: ['Ei erityisvelvoitteita — hyvät käytännöt suositellaan'],
}

interface ClassifyResult {
  risk_level: string
  confidence: number
  annex_iii_category: string
  reasoning: string
  matched_keywords: string[]
}

export default function RiskClassifier() {
  const navigate = useNavigate()
  const { t } = useTranslation()
  const [description, setDescription] = useState('')
  const [result, setResult] = useState<ClassifyResult | null>(null)
  const [loading, setLoading] = useState(false)

  async function handleClassify() {
    if (!description.trim()) return
    setLoading(true)
    try {
      const res = await riskApi.classify(description)
      setResult(res as unknown as ClassifyResult)
    } catch (err) {
      alert(t('common.error') + ': ' + (err as Error).message)
    } finally {
      setLoading(false)
    }
  }

  const obligations = result ? (OBLIGATIONS[result.risk_level] ?? []) : []

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">{t('risk.title')}</h1>
        <p className="text-sm text-muted-foreground">{t('risk.subtitle')}</p>
      </div>

      <div className="space-y-3 rounded-lg border p-6">
        <label className="block text-sm font-medium">{t('risk.describe')}</label>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          rows={5}
          placeholder="Esim. 'Chatbot joka vastaa kuntalaisten kysymyksiin palveluista' tai 'Automaattinen päätöksentekoon perustuva rekrytointityökalu'"
          className="w-full rounded-md border px-3 py-2 text-sm"
        />
        <button
          onClick={handleClassify}
          disabled={loading || !description.trim()}
          className="rounded-md bg-primary px-6 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
        >
          {loading ? t('risk.classifying') : t('risk.classify')}
        </button>
      </div>

      {result && (
        <div className="space-y-4 rounded-lg border p-6">
          <div className="flex items-center gap-3">
            <AlertTriangle className="h-6 w-6" />
            <div>
              <div className="text-sm text-muted-foreground">{t('risk.estimated_level')}</div>
              <div className="flex items-center gap-2">
                <RiskBadge level={result.risk_level} />
                <span className="text-xs text-muted-foreground">
                  {t('risk.confidence', { pct: Math.round(result.confidence * 100) })}
                </span>
              </div>
            </div>
          </div>

          <p className="text-sm">{result.reasoning}</p>

          {result.matched_keywords.length > 0 && (
            <div>
              <div className="mb-1 text-xs font-medium text-muted-foreground">{t('risk.keywords')}</div>
              <div className="flex flex-wrap gap-1">
                {result.matched_keywords.map((kw, i) => (
                  <span key={i} className="rounded bg-muted px-2 py-0.5 text-xs">{kw}</span>
                ))}
              </div>
            </div>
          )}

          {result.annex_iii_category && (
            <div>
              <div className="text-xs font-medium text-muted-foreground">{t('risk.annex_iii')}</div>
              <p className="text-sm">{result.annex_iii_category}</p>
            </div>
          )}

          {obligations.length > 0 && (
            <div>
              <div className="mb-1 text-xs font-medium text-muted-foreground">{t('risk.obligations')}</div>
              <ul className="space-y-1">
                {obligations.map((o, i) => (
                  <li key={i} className="flex gap-2 text-sm">
                    <span className="text-muted-foreground">&bull;</span>
                    {o}
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="flex flex-wrap gap-3 pt-2">
            <button
              onClick={() => navigate(`/systems/new?risk=${result.risk_level}`)}
              className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground hover:opacity-90"
            >
              {t('risk.add_to_register')} <ArrowRight className="h-4 w-4" />
            </button>
            <button
              onClick={() => navigate(`/fria/new`)}
              className="inline-flex items-center gap-2 rounded-md border px-4 py-2 text-sm hover:bg-accent"
            >
              {t('risk.do_fria')}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
