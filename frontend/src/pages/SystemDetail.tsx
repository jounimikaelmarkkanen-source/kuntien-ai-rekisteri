import { useQuery } from '@tanstack/react-query'
import { useParams, Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { systemsApi } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatDate } from '@/lib/utils'
import RiskBadge from '@/components/RiskBadge'
import StatusBadge from '@/components/StatusBadge'
import Attachments from '@/components/Attachments'
import { Pencil, ArrowLeft, FileCheck } from 'lucide-react'

export default function SystemDetail() {
  const { id } = useParams()
  const { isAdmin } = useAuth()
  const { t } = useTranslation()
  const { data: system, isLoading } = useQuery({
    queryKey: ['system', id],
    queryFn: () => systemsApi.get(id!),
    enabled: !!id,
  })

  if (isLoading) return <p className="py-8 text-center text-muted-foreground">{t('common.loading')}</p>
  if (!system) return <p className="py-8 text-center">{t('systems.not_found')}</p>

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="flex items-center gap-3">
        <Link to="/systems" className="rounded p-1 hover:bg-accent">
          <ArrowLeft className="h-5 w-5" />
        </Link>
        <div className="flex-1">
          <h1 className="text-2xl font-bold">{system.name}</h1>
          <p className="text-sm text-muted-foreground">{system.department}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <RiskBadge level={system.risk_level} />
          <StatusBadge status={system.status} />
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <InfoCard label={t('systems.description')} value={system.description} />
        <InfoCard label={t('systems.purpose')} value={system.purpose} />
        <InfoCard label={t('systems.human_oversight_label')} value={system.human_oversight} />
        <InfoCard label={t('systems.transparency_info_label')} value={system.transparency_info} />
        <InfoCard label={t('systems.data_sources_label')} value={Array.isArray(system.data_sources) ? system.data_sources.join(', ') : '-'} />
        <InfoCard label={t('systems.responsible_person')} value={system.responsible_person} />
        <InfoCard label={t('systems.vendor')} value={system.vendor} />
        <InfoCard label={t('systems.legal_basis')} value={system.legal_basis} />
        <InfoCard label={t('systems.impact_assessment')} value={system.impact_assessment} />
        <InfoCard label={t('systems.deployment_date')} value={formatDate(system.deployment_date)} />
        <InfoCard label={t('systems.last_reviewed')} value={formatDate(system.last_reviewed)} />
        <InfoCard label={t('systems.transparency_score')} value={`${system.transparency_score}/100`} />
      </div>

      <div className="flex flex-wrap gap-3">
        {isAdmin && (
          <Link
            to={`/systems/${system.id}/edit`}
            className="inline-flex items-center gap-2 rounded-md border px-4 py-2 text-sm hover:bg-accent"
          >
            <Pencil className="h-4 w-4" /> {t('common.edit')}
          </Link>
        )}
        <Link
          to={`/fria/new?systemId=${system.id}`}
          className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm text-primary-foreground hover:opacity-90"
        >
          <FileCheck className="h-4 w-4" /> {t('systems.do_fria')}
        </Link>
      </div>

      <Attachments entityType="system" entityId={system.id} />
    </div>
  )
}

function InfoCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg border p-3">
      <dt className="text-xs font-medium text-muted-foreground">{label}</dt>
      <dd className="mt-1 text-sm">{value || <span className="text-muted-foreground">-</span>}</dd>
    </div>
  )
}
