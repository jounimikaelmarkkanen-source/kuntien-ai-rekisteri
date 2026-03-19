import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { calendarApi } from '@/lib/api'
import { daysUntil, formatDate } from '@/lib/utils'
import { CalendarDays, Check, Clock } from 'lucide-react'

const MILESTONES = [
  { date: '2024-08-01', title: 'EU AI Act voimaantulo', articles: ['Asetus 2024/1689'], type: 'phase' as const },
  { date: '2025-02-02', title: 'Kielletyt käytännöt + AI-lukutaito', articles: ['Art. 5', 'Art. 4'], type: 'deadline' as const },
  { date: '2025-08-02', title: 'GPAI-velvoitteet', articles: ['Art. 51-56'], type: 'deadline' as const },
  { date: '2026-08-02', title: 'Korkean riskin velvoitteet', articles: ['Liite III', 'Art. 6', 'Art. 26-27', 'Art. 49'], type: 'deadline' as const },
  { date: '2027-08-02', title: 'Korkean riskin erityisalat', articles: ['Liite I'], type: 'deadline' as const },
  { date: '2030-08-02', title: 'Julkishallinnon siirtymäaika päättyy', articles: ['Art. 113'], type: 'phase' as const },
]

export default function Calendar() {
  const { t } = useTranslation()
  const { data: reminders } = useQuery({
    queryKey: ['reminders'],
    queryFn: calendarApi.reminders,
  })

  const today = new Date().toISOString().split('T')[0]

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold">{t('calendar.title')}</h1>
        <p className="text-sm text-muted-foreground">{t('calendar.subtitle')}</p>
      </div>

      {/* Next deadline countdown */}
      {(() => {
        const next = MILESTONES.find((m) => m.date > today)
        if (!next) return null
        const days = daysUntil(next.date)
        const urgent = days < 180
        return (
          <div className={`rounded-lg border p-6 text-center ${urgent ? 'border-red-300 bg-red-50' : 'bg-card'}`}>
            <CalendarDays className={`mx-auto mb-2 h-8 w-8 ${urgent ? 'text-red-600' : 'text-primary'}`} />
            <div className={`text-4xl font-bold ${urgent ? 'text-red-700' : ''}`}>
              {days} {t('calendar.days_label')}
            </div>
            <div className="text-sm font-medium">{next.title}</div>
            <div className="mt-1 text-xs text-muted-foreground">
              {formatDate(next.date)} &middot; {next.articles.join(', ')}
            </div>
          </div>
        )
      })()}

      {/* Timeline */}
      <div className="space-y-0">
        <h2 className="mb-4 font-medium">{t('calendar.timeline')}</h2>
        <div className="relative border-l-2 border-gray-200 pl-6">
          {MILESTONES.map((m) => {
            const isPast = m.date <= today
            const days = daysUntil(m.date)
            return (
              <div key={m.date} className="relative mb-6 last:mb-0">
                <div className={`absolute -left-[31px] flex h-4 w-4 items-center justify-center rounded-full border-2 ${
                  isPast ? 'border-green-500 bg-green-500' : days < 180 ? 'border-red-500 bg-white' : 'border-gray-300 bg-white'
                }`}>
                  {isPast && <Check className="h-2.5 w-2.5 text-white" />}
                </div>
                <div className={isPast ? 'opacity-60' : ''}>
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium">{formatDate(m.date)}</span>
                    {!isPast && (
                      <span className={`rounded-full px-2 py-0.5 text-xs ${
                        days < 180 ? 'bg-red-100 text-red-700' : 'bg-blue-100 text-blue-700'
                      }`}>
                        {days} {t('calendar.days_label')}
                      </span>
                    )}
                  </div>
                  <div className="text-sm font-medium">{m.title}</div>
                  <div className="text-xs text-muted-foreground">{m.articles.join(', ')}</div>
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* Custom reminders */}
      {reminders && reminders.length > 0 && (
        <div>
          <h2 className="mb-3 font-medium">{t('calendar.reminders')}</h2>
          <div className="space-y-2">
            {reminders.map((r) => (
              <div key={r.id} className={`flex items-center gap-3 rounded-md border p-3 ${r.completed ? 'opacity-50' : ''}`}>
                <Clock className="h-4 w-4 text-muted-foreground" />
                <div className="flex-1">
                  <div className="text-sm font-medium">{r.title}</div>
                  <div className="text-xs text-muted-foreground">{formatDate(r.due_date)}</div>
                </div>
                {r.completed && <Check className="h-4 w-4 text-green-600" />}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
