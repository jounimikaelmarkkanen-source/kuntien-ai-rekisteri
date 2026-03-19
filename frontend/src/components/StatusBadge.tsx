import { cn } from '@/lib/utils'

const colors: Record<string, string> = {
  active: 'bg-blue-100 text-blue-800',
  planned: 'bg-purple-100 text-purple-800',
  retired: 'bg-gray-100 text-gray-500',
}

const labels: Record<string, string> = {
  active: 'Aktiivinen',
  planned: 'Suunniteltu',
  retired: 'Poistettu',
}

export default function StatusBadge({ status }: { status: string }) {
  return (
    <span className={cn('inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium', colors[status] || 'bg-gray-100')}>
      {labels[status] || status}
    </span>
  )
}
