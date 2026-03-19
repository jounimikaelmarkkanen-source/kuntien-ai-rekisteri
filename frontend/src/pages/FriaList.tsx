import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { friaApi } from '@/lib/api'
import { formatDate, FRIA_STATUS_LABELS } from '@/lib/utils'
import { Plus, FileCheck } from 'lucide-react'

const riskColors: Record<string, string> = {
  hyvaksyttava: 'bg-green-100 text-green-800',
  huomioitava: 'bg-yellow-100 text-yellow-800',
  huolestuttava: 'bg-orange-100 text-orange-800',
  kriittinen: 'bg-red-100 text-red-800',
  acceptable: 'bg-green-100 text-green-800',
  attention_needed: 'bg-yellow-100 text-yellow-800',
  concerning: 'bg-orange-100 text-orange-800',
  critical: 'bg-red-100 text-red-800',
}

export default function FriaList() {
  const { t } = useTranslation()
  const { data, isLoading } = useQuery({
    queryKey: ['fria'],
    queryFn: friaApi.list,
  })

  const assessments = Array.isArray(data) ? data : []

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">{t('fria.title')}</h1>
          <p className="text-sm text-muted-foreground">{t('fria.subtitle_list')}</p>
        </div>
        <Link
          to="/fria/new"
          className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
        >
          <Plus className="h-4 w-4" />
          {t('fria.new')}
        </Link>
      </div>

      {isLoading ? (
        <p className="py-8 text-center text-muted-foreground">{t('common.loading')}</p>
      ) : assessments.length === 0 ? (
        <div className="rounded-lg border border-dashed p-12 text-center">
          <FileCheck className="mx-auto mb-3 h-10 w-10 text-muted-foreground" />
          <h3 className="font-medium">{t('fria.no_assessments')}</h3>
          <p className="text-sm text-muted-foreground">{t('fria.start_first')}</p>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {assessments.map((a) => (
            <Link
              key={a.id}
              to={`/fria/${a.id}`}
              className="rounded-lg border p-4 transition-shadow hover:shadow-md"
            >
              <div className="mb-2 flex items-center justify-between">
                <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${riskColors[a.overall_risk_level] || 'bg-gray-100'}`}>
                  {a.overall_risk_level}
                </span>
                <span className="text-xs text-muted-foreground">{FRIA_STATUS_LABELS[a.status] || a.status}</span>
              </div>
              <h3 className="font-medium">{a.system_name}</h3>
              <p className="mt-1 text-xs text-muted-foreground line-clamp-2">{a.system_description}</p>
              <div className="mt-3 flex items-center justify-between text-xs text-muted-foreground">
                <span>{t('fria.score')}: {a.overall_score}</span>
                <span>{formatDate(a.assessment_date)}</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
