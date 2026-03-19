import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { publicApi } from '@/lib/api'
import type { AiSystem } from '@/types'
import RiskBadge from '@/components/RiskBadge'
import { Shield, ExternalLink } from 'lucide-react'

export default function PublicRegister() {
  const { id } = useParams()
  const { t } = useTranslation()
  const [systems, setSystems] = useState<AiSystem[]>([])
  const [orgName, setOrgName] = useState('')
  const [selected, setSelected] = useState<AiSystem | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (id) {
      publicApi.get(id).then((s) => {
        setSelected(s)
        setLoading(false)
      }).catch(() => setLoading(false))
    } else {
      publicApi.list().then((res) => {
        setSystems(res.items || [])
        setOrgName(res.org_name || 'Kuntaorganisaatio')
        setLoading(false)
      }).catch(() => setLoading(false))
    }
  }, [id])

  if (loading) return <div className="flex min-h-screen items-center justify-center">{t('common.loading')}</div>

  // Single system view
  if (selected) {
    return (
      <div className="min-h-screen bg-gray-50">
        <header className="border-b bg-white">
          <div className="mx-auto flex max-w-4xl items-center gap-3 px-6 py-4">
            <Shield className="h-6 w-6 text-blue-600" />
            <a href="/register" className="text-lg font-bold hover:underline">{t('public.title')}</a>
          </div>
        </header>
        <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
          <div className="rounded-lg border bg-white p-6">
            <div className="mb-4 flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-bold">{selected.name}</h1>
              <RiskBadge level={selected.risk_level} />
            </div>
            <dl className="grid gap-4 md:grid-cols-2">
              <DD label={t('public.description_label')} value={selected.description} />
              <DD label={t('public.purpose_label')} value={selected.purpose} />
              <DD label={t('public.department_label')} value={selected.department} />
              <DD label={t('public.human_oversight_label')} value={selected.human_oversight} />
              <DD label={t('public.transparency_label')} value={selected.transparency_info} />
              <DD label={t('public.data_sources_label')} value={Array.isArray(selected.data_sources) ? selected.data_sources.join(', ') : '-'} />
              <DD label={t('public.legal_basis_label')} value={selected.legal_basis} />
              <DD label={t('public.responsible_label')} value={selected.responsible_person} />
            </dl>
          </div>
        </main>
      </div>
    )
  }

  // List view
  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-4xl items-center gap-3 px-6 py-4">
          <Shield className="h-6 w-6 text-blue-600" />
          <div>
            <h1 className="text-lg font-bold">{t('public.title')}</h1>
            <p className="text-sm text-gray-500">{orgName}</p>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        <p className="mb-6 text-sm text-gray-600">{t('public.description')}</p>

        {systems.length === 0 ? (
          <p className="py-12 text-center text-gray-400">{t('public.empty')}</p>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {systems.filter(s => s.status !== 'retired').map((s) => (
              <a
                key={s.id}
                href={`/register/${s.id}`}
                className="group rounded-lg border bg-white p-5 transition-shadow hover:shadow-md"
              >
                <div className="mb-2 flex items-center justify-between">
                  <RiskBadge level={s.risk_level} />
                  <ExternalLink className="h-4 w-4 text-gray-300 group-hover:text-gray-500" />
                </div>
                <h3 className="font-semibold">{s.name}</h3>
                <p className="mt-1 text-sm text-gray-500">{s.department}</p>
                <p className="mt-2 text-sm text-gray-600 line-clamp-2">{s.purpose}</p>
                {s.human_oversight && (
                  <p className="mt-2 text-xs text-gray-400">
                    {t('public.human_oversight_short')}: {s.human_oversight.substring(0, 80)}...
                  </p>
                )}
              </a>
            ))}
          </div>
        )}
      </main>

      <footer className="border-t bg-white py-4 text-center text-xs text-gray-400">
        {t('public.footer')}
      </footer>
    </div>
  )
}

function DD({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs font-medium text-gray-500">{label}</dt>
      <dd className="mt-1 text-sm">{value || <span className="text-gray-300">-</span>}</dd>
    </div>
  )
}
