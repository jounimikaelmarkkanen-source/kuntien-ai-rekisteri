import { NavLink } from 'react-router-dom'
import { useAuth } from '@/lib/auth'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import LanguageSwitcher from './LanguageSwitcher'
import {
  LayoutDashboard, Server, Shield, AlertTriangle,
  CalendarDays, Settings, LogOut, Globe, FileCheck, Search
} from 'lucide-react'

export default function Sidebar() {
  const { user, isAdmin, logout } = useAuth()
  const { t } = useTranslation()

  const links = [
    { to: '/', label: t('nav.dashboard'), icon: LayoutDashboard },
    { to: '/systems', label: t('nav.systems'), icon: Server },
    { to: '/prescreen', label: t('nav.prescreen'), icon: Search },
    { to: '/fria', label: t('nav.fria'), icon: FileCheck },
    { to: '/risk', label: t('nav.risk'), icon: AlertTriangle },
    { to: '/calendar', label: t('nav.calendar'), icon: CalendarDays },
  ]

  return (
    <aside className="flex h-full w-64 flex-col border-r bg-card">
      <div className="border-b p-4">
        <div className="flex items-center gap-2">
          <Shield className="h-6 w-6 text-primary" />
          <div>
            <h1 className="text-sm font-bold">{t('app.title')}</h1>
            <p className="text-xs text-muted-foreground">{t('app.subtitle')}</p>
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 p-2">
        {links.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors',
                isActive
                  ? 'bg-primary/10 text-primary font-medium'
                  : 'text-muted-foreground hover:bg-accent hover:text-foreground'
              )
            }
          >
            <Icon className="h-4 w-4" />
            {label}
          </NavLink>
        ))}

        <div className="my-3 border-t" />

        <a
          href="/register"
          target="_blank"
          className="flex items-center gap-3 rounded-md px-3 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-foreground"
        >
          <Globe className="h-4 w-4" />
          {t('nav.public_register')}
        </a>

        {isAdmin && (
          <NavLink
            to="/settings"
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors',
                isActive
                  ? 'bg-primary/10 text-primary font-medium'
                  : 'text-muted-foreground hover:bg-accent hover:text-foreground'
              )
            }
          >
            <Settings className="h-4 w-4" />
            {t('nav.settings')}
          </NavLink>
        )}
      </nav>

      <div className="border-t p-3 space-y-2">
        <LanguageSwitcher />
        <div className="flex items-center justify-between">
          <div className="text-xs">
            <p className="font-medium">{user?.username}</p>
            <p className="text-muted-foreground">
              {user?.role === 'admin' ? t('settings.admin_role') : t('settings.user_role')}
            </p>
          </div>
          <button onClick={logout} className="rounded p-1.5 hover:bg-accent" title={t('nav.logout')}>
            <LogOut className="h-4 w-4 text-muted-foreground" />
          </button>
        </div>
      </div>
    </aside>
  )
}
