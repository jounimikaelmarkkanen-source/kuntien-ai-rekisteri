import { useState, useEffect } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { systemsApi } from '@/lib/api'
import type { AiSystem } from '@/types'

const RISK_LEVELS = ['minimal', 'limited', 'high', 'prohibited'] as const
const STATUSES = ['planned', 'active', 'retired'] as const

export default function SystemForm() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { t } = useTranslation()
  const isEdit = !!id
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({
    name: '',
    description: '',
    purpose: '',
    department: '',
    risk_level: 'minimal',
    status: 'planned',
    data_sources: '',
    transparency_info: '',
    responsible_person: '',
    vendor: '',
    human_oversight: '',
    deployment_date: '',
    legal_basis: '',
    plain_summary: '',
    contact_email: '',
  })

  useEffect(() => {
    if (isEdit) {
      systemsApi.get(id).then((s: AiSystem) =>
        setForm({
          ...s,
          data_sources: Array.isArray(s.data_sources) ? s.data_sources.join(', ') : '',
          plain_summary: (s as any).plain_summary ?? '',
          contact_email: (s as any).contact_email ?? '',
        })
      )
    }
  }, [id, isEdit])

  function set(field: string, value: string) {
    setForm((f) => ({ ...f, [field]: value }))
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setSaving(true)
    const payload = {
      ...form,
      data_sources: form.data_sources.split(',').map((s) => s.trim()).filter(Boolean),
    }
    try {
      if (isEdit) {
        await systemsApi.update(id, payload as Partial<AiSystem>)
      } else {
        await systemsApi.create(payload as Partial<AiSystem>)
      }
      navigate('/systems')
    } catch (err) {
      alert(t('common.error') + ': ' + (err as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <h1 className="text-2xl font-bold">
        {isEdit ? t('systems.edit') : t('systems.add_new')}
      </h1>

      <form onSubmit={handleSubmit} className="space-y-4">
        <Field label={`${t('systems.name')} *`} value={form.name} onChange={(v) => set('name', v)} required />
        <TextArea label={`${t('systems.description')} *`} value={form.description} onChange={(v) => set('description', v)} required />
        <TextArea label={`${t('systems.purpose')} *`} value={form.purpose} onChange={(v) => set('purpose', v)} required />
        <Field label={`${t('systems.responsible_dept')} *`} value={form.department} onChange={(v) => set('department', v)} required />

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-sm font-medium">{t('systems.risk_level')} *</label>
            <select
              value={form.risk_level}
              onChange={(e) => set('risk_level', e.target.value)}
              className="w-full rounded-md border px-3 py-2 text-sm"
            >
              {RISK_LEVELS.map((r) => (
                <option key={r} value={r}>{t(`risk.${r}_label`)}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium">{t('systems.status')}</label>
            <select
              value={form.status}
              onChange={(e) => set('status', e.target.value)}
              className="w-full rounded-md border px-3 py-2 text-sm"
            >
              {STATUSES.map((s) => (
                <option key={s} value={s}>{t(`status.${s}`)}</option>
              ))}
            </select>
          </div>
        </div>

        <Field label={t('systems.data_sources')} value={form.data_sources} onChange={(v) => set('data_sources', v)} />
        <TextArea label={t('systems.transparency_info')} value={form.transparency_info} onChange={(v) => set('transparency_info', v)} />
        <Field label={t('systems.responsible_person')} value={form.responsible_person} onChange={(v) => set('responsible_person', v)} />
        <Field label={t('systems.vendor')} value={form.vendor} onChange={(v) => set('vendor', v)} />
        <TextArea label={t('systems.human_oversight')} value={form.human_oversight} onChange={(v) => set('human_oversight', v)} />
        <Field label={t('systems.deployment_date')} value={form.deployment_date} onChange={(v) => set('deployment_date', v)} type="date" />
        <Field label={t('systems.legal_basis')} value={form.legal_basis} onChange={(v) => set('legal_basis', v)} placeholder="esim. GDPR Art. 6(1)(e)" />

        <TextArea
          label={t('systems.plain_summary')}
          value={form.plain_summary}
          onChange={(v) => set('plain_summary', v)}
          placeholder="Esim. 'Tämä tekoäly auttaa asiakaspalvelua vastaamaan kysymyksiisi nopeammin. Se ei tee päätöksiä puolestasi.'"
        />
        <Field
          label={t('systems.contact_email')}
          value={form.contact_email}
          onChange={(v) => set('contact_email', v)}
          type="email"
          placeholder="esim. tekoaly@kunta.fi"
        />

        <div className="flex gap-3 pt-4">
          <button
            type="submit"
            disabled={saving}
            className="rounded-md bg-primary px-6 py-2 text-sm font-medium text-primary-foreground hover:opacity-90 disabled:opacity-50"
          >
            {saving ? t('common.saving') : t('common.save')}
          </button>
          <button
            type="button"
            onClick={() => navigate('/systems')}
            className="rounded-md border px-6 py-2 text-sm hover:bg-accent"
          >
            {t('common.cancel')}
          </button>
        </div>
      </form>
    </div>
  )
}

function Field({ label, value, onChange, required, type = 'text', placeholder }: {
  label: string; value: string; onChange: (v: string) => void; required?: boolean; type?: string; placeholder?: string
}) {
  return (
    <div>
      <label className="mb-1 block text-sm font-medium">{label}</label>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        required={required}
        placeholder={placeholder}
        className="w-full rounded-md border px-3 py-2 text-sm"
      />
    </div>
  )
}

function TextArea({ label, value, onChange, required, placeholder }: {
  label: string; value: string; onChange: (v: string) => void; required?: boolean; placeholder?: string
}) {
  return (
    <div>
      <label className="mb-1 block text-sm font-medium">{label}</label>
      <textarea
        value={value}
        onChange={(e) => onChange(e.target.value)}
        required={required}
        placeholder={placeholder}
        rows={3}
        className="w-full rounded-md border px-3 py-2 text-sm"
      />
    </div>
  )
}
