import { type ClassValue, clsx } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { format, parseISO } from 'date-fns'
import { fi } from 'date-fns/locale'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(dateStr: string, fmt = 'dd.MM.yyyy'): string {
  if (!dateStr) return '—'
  try {
    return format(parseISO(dateStr), fmt, { locale: fi })
  } catch {
    return dateStr
  }
}

export function formatDateTime(dateStr: string): string {
  return formatDate(dateStr, 'dd.MM.yyyy HH:mm')
}

export function daysUntil(dateStr: string): number {
  const target = parseISO(dateStr)
  const now = new Date()
  const diff = target.getTime() - now.getTime()
  return Math.ceil(diff / (1000 * 60 * 60 * 24))
}

export const RISK_LABELS: Record<string, string> = {
  prohibited: 'Kielletty',
  high: 'Korkea riski',
  limited: 'Rajallinen riski',
  minimal: 'Minimaalinen riski',
}

export const STATUS_LABELS: Record<string, string> = {
  active: 'Aktiivinen',
  planned: 'Suunniteltu',
  retired: 'Poistettu käytöstä',
}

export const FRIA_STATUS_LABELS: Record<string, string> = {
  draft: 'Luonnos',
  completed: 'Valmis',
  approved: 'Hyväksytty',
}
