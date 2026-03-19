import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { dashboardApi } from '@/lib/api'
import { daysUntil } from '@/lib/utils'
import { Server, AlertTriangle, FileCheck, CalendarDays } from 'lucide-react'

export default function Dashboard() {
  const { t } = useTranslation()
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard'],
    queryFn: dashboardApi.stats,
  })

  if (isLoading) return <div className="p-8 text-center text-muted-foreground">{t('common.loading')}</div>

  const raw = data || {
    total_systems: 0,
    by_risk_level: {},
    by_status: {},
    fria_total: 0,
    fria_completed: 0,
    upcoming_milestones: [],
    transparency_avg: 0,
    high_risk_without_fria: 0,
  }

  const stats = {
    total_systems: raw.total_systems,
    active_systems: raw.by_status?.active || 0,
    risk_distribution: raw.by_risk_level || {},
    open_fria_count: raw.fria_total - raw.fria_completed,
    next_deadline: raw.upcoming_milestones?.[0]
      ? { date: raw.upcoming_milestones[0].date, title: raw.upcoming_milestones[0].title }
      : null,
    warnings: raw.high_risk_without_fria > 0
      ? [t('dashboard.high_risk_without_fria', { count: raw.high_risk_without_fria })]
      : [],
  }

  const deadlineDays = stats.next_deadline ? daysUntil(stats.next_deadline.date) : null

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">{t('dashboard.title')}</h1>
        <p className="text-muted-foreground">{t('dashboard.subtitle')}</p>
      </div>

      <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          icon={<Server className="h-5 w-5 text-blue-600" />}
          label={t('dashboard.systems')}
          value={stats.total_systems}
          sub={`${stats.active_systems} ${t('dashboard.active')}`}
        />
        <StatCard
          icon={<AlertTriangle className="h-5 w-5 text-orange-600" />}
          label={t('dashboard.high_risk')}
          value={stats.risk_distribution.high || 0}
          sub={`${stats.risk_distribution.limited || 0} ${t('dashboard.limited')}`}
        />
        <StatCard
          icon={<FileCheck className="h-5 w-5 text-green-600" />}
          label={t('dashboard.fria_assessments')}
          value={stats.open_fria_count}
          sub={t('dashboard.open_assessments')}
        />
        <StatCard
          icon={<CalendarDays className="h-5 w-5 text-purple-600" />}
          label={t('dashboard.next_deadline')}
          value={deadlineDays !== null ? `${deadlineDays} ${t('dashboard.days')}` : '-'}
          sub={stats.next_deadline?.title || t('dashboard.no_upcoming')}
          urgent={deadlineDays !== null && deadlineDays < 180}
        />
      </div>

      {stats.warnings.length > 0 && (
        <div className="rounded-lg border border-orange-200 bg-orange-50 p-4">
          <h3 className="mb-2 font-medium text-orange-800">{t('dashboard.warnings')}</h3>
          <ul className="space-y-1">
            {stats.warnings.map((w, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-orange-700">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                {w}
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="rounded-lg border p-4">
        <h3 className="mb-3 font-medium">{t('dashboard.risk_distribution')}</h3>
        <div className="flex flex-wrap gap-4">
          {(['minimal', 'limited', 'high', 'prohibited'] as const).map((level) => {
            const count = stats.risk_distribution[level] || 0
            const total = stats.total_systems || 1
            const pct = Math.round((count / total) * 100)
            const colors: Record<string, string> = {
              minimal: 'bg-green-500',
              limited: 'bg-yellow-500',
              high: 'bg-red-500',
              prohibited: 'bg-black',
            }
            const labelKeys: Record<string, string> = {
              minimal: 'risk.minimal_label',
              limited: 'risk.limited_label',
              high: 'risk.high_label',
              prohibited: 'risk.prohibited_label',
            }
            return (
              <div key={level} className="min-w-[120px] flex-1">
                <div className="mb-1 flex justify-between text-xs">
                  <span>{t(labelKeys[level])}</span>
                  <span className="font-medium">{count}</span>
                </div>
                <div className="h-2 rounded-full bg-gray-100">
                  <div
                    className={`h-2 rounded-full ${colors[level]}`}
                    style={{ width: `${pct}%` }}
                  />
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

function StatCard({
  icon,
  label,
  value,
  sub,
  urgent,
}: {
  icon: React.ReactNode
  label: string
  value: number | string
  sub: string
  urgent?: boolean
}) {
  return (
    <div className={`rounded-lg border p-4 ${urgent ? 'border-red-300 bg-red-50' : 'bg-card'}`}>
      <div className="mb-2 flex items-center justify-between">
        <span className="text-sm text-muted-foreground">{label}</span>
        {icon}
      </div>
      <div className="text-2xl font-bold">{value}</div>
      <p className="text-xs text-muted-foreground">{sub}</p>
    </div>
  )
}
