import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { systemsApi } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatDate } from '@/lib/utils'
import RiskBadge from '@/components/RiskBadge'
import StatusBadge from '@/components/StatusBadge'
import { Plus, Search } from 'lucide-react'

export default function Systems() {
  const { isAdmin } = useAuth()
  const { t } = useTranslation()
  const [search, setSearch] = useState('')
  const [riskFilter, setRiskFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')

  const params: Record<string, string> = {}
  if (riskFilter) params.risk_level = riskFilter
  if (statusFilter) params.status = statusFilter
  if (search) params.search = search

  const { data, isLoading } = useQuery({
    queryKey: ['systems', params],
    queryFn: () => systemsApi.list(params),
  })

  const systems = Array.isArray(data) ? data : []

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">{t('systems.title')}</h1>
          <p className="text-sm text-muted-foreground">{t('systems.subtitle')}</p>
        </div>
        {isAdmin && (
          <Link
            to="/systems/new"
            className="inline-flex items-center gap-2 rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:opacity-90"
          >
            <Plus className="h-4 w-4" />
            {t('systems.add')}
          </Link>
        )}
      </div>

      <div className="flex flex-col gap-3 sm:flex-row">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <input
            type="text"
            placeholder={t('systems.search_placeholder')}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full rounded-md border pl-9 pr-3 py-2 text-sm"
          />
        </div>
        <select
          value={riskFilter}
          onChange={(e) => setRiskFilter(e.target.value)}
          className="rounded-md border px-3 py-2 text-sm"
        >
          <option value="">{t('systems.all_risk_levels')}</option>
          <option value="minimal">{t('risk.minimal_label')}</option>
          <option value="limited">{t('risk.limited_label')}</option>
          <option value="high">{t('risk.high_label')}</option>
          <option value="prohibited">{t('risk.prohibited_label')}</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-md border px-3 py-2 text-sm"
        >
          <option value="">{t('systems.all_statuses')}</option>
          <option value="active">{t('status.active')}</option>
          <option value="planned">{t('status.planned')}</option>
          <option value="retired">{t('status.retired')}</option>
        </select>
      </div>

      {isLoading ? (
        <p className="py-8 text-center text-muted-foreground">{t('common.loading')}</p>
      ) : systems.length === 0 ? (
        <p className="py-8 text-center text-muted-foreground">{t('systems.no_systems')}</p>
      ) : (
        <div className="overflow-x-auto rounded-lg border">
          <table className="w-full text-sm">
            <thead className="bg-muted/50">
              <tr>
                <th className="px-4 py-3 text-left font-medium">{t('systems.name')}</th>
                <th className="px-4 py-3 text-left font-medium">{t('systems.department')}</th>
                <th className="px-4 py-3 text-left font-medium">{t('systems.risk_level')}</th>
                <th className="px-4 py-3 text-left font-medium">{t('systems.status')}</th>
                <th className="px-4 py-3 text-left font-medium">{t('systems.transparency')}</th>
                <th className="px-4 py-3 text-left font-medium">{t('systems.reviewed')}</th>
              </tr>
            </thead>
            <tbody className="divide-y">
              {systems.map((s) => (
                <tr key={s.id} className="hover:bg-muted/30">
                  <td className="px-4 py-3">
                    <Link to={`/systems/${s.id}`} className="font-medium text-primary hover:underline">
                      {s.name}
                    </Link>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">{s.department}</td>
                  <td className="px-4 py-3"><RiskBadge level={s.risk_level} /></td>
                  <td className="px-4 py-3"><StatusBadge status={s.status} /></td>
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <div className="h-2 w-16 rounded-full bg-gray-100">
                        <div
                          className="h-2 rounded-full bg-primary"
                          style={{ width: `${s.transparency_score}%` }}
                        />
                      </div>
                      <span className="text-xs text-muted-foreground">{s.transparency_score}%</span>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">{formatDate(s.last_reviewed)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
