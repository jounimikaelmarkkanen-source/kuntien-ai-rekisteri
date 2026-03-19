import { cn } from '@/lib/utils'

const colors: Record<string, string> = {
  prohibited: 'bg-black text-white',
  high: 'bg-red-100 text-red-800 border-red-200',
  limited: 'bg-yellow-100 text-yellow-800 border-yellow-200',
  minimal: 'bg-green-100 text-green-800 border-green-200',
}

const labels: Record<string, string> = {
  prohibited: 'Kielletty',
  high: 'Korkea',
  limited: 'Rajallinen',
  minimal: 'Minimaalinen',
}

export default function RiskBadge({ level }: { level: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium',
        colors[level] || 'bg-gray-100 text-gray-800'
      )}
    >
      {labels[level] || level}
    </span>
  )
}
