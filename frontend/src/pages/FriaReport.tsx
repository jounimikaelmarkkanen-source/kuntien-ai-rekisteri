import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useParams, Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { friaApi } from '@/lib/api'
import { formatDate } from '@/lib/utils'
import Attachments from '@/components/Attachments'
import { ArrowLeft, Download, Loader2, Shield, FileText, CheckCircle } from 'lucide-react'

// Värilogiikka 1-9 -asteikolle (1 = pieni riski, 9 = suuri riski)
function scoreColor(score: number): string {
  if (score <= 3) return 'bg-green-500'
  if (score <= 5) return 'bg-yellow-500'
  if (score <= 7) return 'bg-orange-500'
  return 'bg-red-500'
}

function riskLevelColor(level: string): string {
  const map: Record<string, string> = {
    acceptable: 'text-green-600',
    low: 'text-green-500',
    moderate: 'text-yellow-600',
    high: 'text-orange-600',
    critical: 'text-red-600',
  }
  return map[level] ?? 'text-gray-600'
}

export default function FriaReport() {
  const { id } = useParams()
  const { t } = useTranslation()
  const { data: assessment, isLoading } = useQuery({
    queryKey: ['fria', id],
    queryFn: () => friaApi.get(id!),
    enabled: !!id,
  })

  const [downloading, setDownloading] = useState(false)

  async function handleDownloadPdf() {
    if (!assessment) return
    setDownloading(true)
    try {
      const token = localStorage.getItem('air_token')
      const res = await fetch(`/api/fria/${assessment.id}/pdf`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!res.ok) throw new Error(await res.text())
      const blob = await res.blob()
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `fria_${assessment.system_name.replace(/\s+/g, '_').substring(0, 30)}.pdf`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      alert('PDF-lataus epäonnistui: ' + (err as Error).message)
    } finally {
      setDownloading(false)
    }
  }

  if (isLoading) return <p className="py-8 text-center text-muted-foreground">{t('common.loading')}</p>
  if (!assessment) return <p className="py-8 text-center">{t('fria.not_found')}</p>

  const categories = assessment.categories || {}
  const maxScore = Object.values(categories).some((c: any) => (c.score ?? 0) > 3) ? 9 : 3
  const version = (assessment as any).version ?? 1

  const dpiaReference = (assessment as any).dpia_reference ?? ''
  const dpiaCovers: string[] = (assessment as any).dpia_covers ?? []
  const mitigations: any[] = (assessment as any).mitigations ?? []

  // Riskitason käännös
  const riskLevelMap: Record<string, string> = {
    acceptable: t('risk.acceptable'),
    low: t('fria.low'),
    moderate: t('risk.attention_needed'),
    high: t('risk.high'),
    critical: t('risk.critical'),
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      {/* Otsikkorivi */}
      <div className="flex items-center gap-3">
        <Link to="/fria" className="rounded p-1 hover:bg-accent">
          <ArrowLeft className="h-5 w-5" />
        </Link>
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold">{t('fria.report_title')}</h1>
            {version > 1 && (
              <span className="rounded-full bg-blue-100 px-2 py-0.5 text-xs font-medium text-blue-700">
                v{version}
              </span>
            )}
          </div>
          <p className="text-sm text-muted-foreground">{assessment.system_name}</p>
        </div>
        <button
          onClick={handleDownloadPdf}
          disabled={downloading}
          className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground hover:opacity-90 disabled:opacity-50"
        >
          {downloading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
          {downloading ? t('fria.downloading') : t('fria.download_pdf')}
        </button>
      </div>

      {/* Yhteenveto-kortit */}
      <div className="grid gap-3 grid-cols-1 sm:grid-cols-3">
        <div className="rounded-lg border p-3 text-center">
          <div className="text-xs text-muted-foreground">{t('fria.overall_score')}</div>
          <div className="text-2xl font-bold">{Number(assessment.overall_score).toFixed(2)}</div>
          <div className="text-xs text-muted-foreground">{t('fria.scale_label', { max: maxScore })}</div>
        </div>
        <div className="rounded-lg border p-3 text-center">
          <div className="text-xs text-muted-foreground">{t('fria.risk_level')}</div>
          <div className={`text-lg font-semibold capitalize ${riskLevelColor(assessment.overall_risk_level)}`}>
            {riskLevelMap[assessment.overall_risk_level] ?? assessment.overall_risk_level}
          </div>
        </div>
        <div className="rounded-lg border p-3 text-center">
          <div className="text-xs text-muted-foreground">{t('fria.date')}</div>
          <div className="text-lg font-semibold">{formatDate(assessment.assessment_date)}</div>
        </div>
      </div>

      {/* Järjestelmätiedot */}
      <div className="rounded-lg border p-4">
        <div className="mb-1 flex items-center gap-2">
          <FileText className="h-4 w-4 text-muted-foreground" />
          <h3 className="font-medium">{t('fria.system_label')}</h3>
        </div>
        <p className="text-sm">{assessment.system_name}</p>
        <p className="mt-1 text-sm text-muted-foreground">{assessment.system_description}</p>
        {assessment.assessor && (
          <p className="mt-2 text-xs text-muted-foreground">{t('fria.assessor_label')}: {assessment.assessor}</p>
        )}
      </div>

      {/* DPIA-viite (näytetään jos olemassa) */}
      {dpiaReference && (
        <div className="rounded-lg border border-blue-200 bg-blue-50 p-4">
          <div className="mb-1 flex items-center gap-2">
            <Shield className="h-4 w-4 text-blue-600" />
            <h3 className="font-medium text-blue-800">{t('fria.dpia_reference_label')}</h3>
          </div>
          <p className="text-sm text-blue-700">{dpiaReference}</p>
          {dpiaCovers.length > 0 && (
            <div className="mt-2">
              <div className="text-xs font-medium text-blue-600">{t('fria.dpia_covers')}</div>
              <ul className="mt-1 space-y-0.5">
                {dpiaCovers.map((item, i) => (
                  <li key={i} className="flex gap-2 text-xs text-blue-700">
                    <span>&bull;</span>
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {/* Kategoriakohtaiset tulokset */}
      <div className="space-y-3">
        <h3 className="font-medium">{t('fria.category_results')}</h3>
        {Object.entries(categories).map(([key, cat]: [string, any]) => {
          const score = cat.score ?? 0
          const label = cat.title || cat.name_fi || key
          const answered = cat.questions_answered ?? 0
          const total = cat.questions_total ?? 0
          const pct = (score / maxScore) * 100
          const barColor = scoreColor(score)
          return (
            <div key={key} className="rounded-md border p-3">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-sm font-medium">{label}</span>
                <span className="text-xs text-muted-foreground">
                  {score.toFixed(2)} / {maxScore}
                  {total > 0 && ` (${answered}/${total} ${t('fria.answered')})`}
                </span>
              </div>
              <div className="h-2 rounded-full bg-gray-100">
                <div
                  className={`h-2 rounded-full ${barColor}`}
                  style={{ width: `${Math.min(pct, 100)}%` }}
                />
              </div>
              {cat.risk_level && (
                <div className="mt-1 text-right text-xs text-muted-foreground">
                  {cat.risk_level}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Lieventämistoimenpiteet */}
      {mitigations.length > 0 && (
        <div className="rounded-lg border p-4">
          <div className="mb-2 flex items-center gap-2">
            <CheckCircle className="h-4 w-4 text-green-600" />
            <h3 className="font-medium">{t('fria.mitigations_title')}</h3>
          </div>
          <p className="mb-2 text-xs text-muted-foreground">
            {t('fria.mitigations_documented', { count: mitigations.length })}
          </p>
          <ul className="space-y-2">
            {mitigations.map((m: any, i: number) => (
              <li key={i} className="rounded-md bg-muted/50 px-3 py-2 text-sm">
                {typeof m === 'string' ? m : (m.description || m.title || JSON.stringify(m))}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Suositukset */}
      {assessment.recommendations && assessment.recommendations.length > 0 && (
        <div className="rounded-lg border p-4">
          <h3 className="mb-2 font-medium">{t('fria.recommendations')}</h3>
          <ul className="space-y-1">
            {assessment.recommendations.map((r, i) => (
              <li key={i} className="flex gap-2 text-sm">
                <span className="text-muted-foreground">{i + 1}.</span>
                {r}
              </li>
            ))}
          </ul>
        </div>
      )}

      <Attachments entityType="fria" entityId={assessment.id} />
    </div>
  )
}
