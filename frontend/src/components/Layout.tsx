import { useState, useEffect } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Menu } from 'lucide-react'
import Sidebar from './Sidebar'
import { cn } from '@/lib/utils'

export default function Layout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()
  const { t } = useTranslation()

  // Suljetaan sidebar navigoitaessa
  useEffect(() => {
    setSidebarOpen(false)
  }, [location.pathname])

  return (
    <div className="flex h-screen bg-background">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 md:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar — mobiilissa liukuu sivulta, desktopilla pysyvä */}
      <div
        className={cn(
          'fixed inset-y-0 left-0 z-50 w-64 transform transition-transform duration-200 md:relative md:translate-x-0 md:block',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <Sidebar />
      </div>

      {/* Pääsisältö */}
      <main className="flex min-w-0 flex-1 flex-col overflow-auto">
        {/* Mobile header */}
        <div className="flex items-center gap-3 border-b p-3 md:hidden">
          <button
            onClick={() => setSidebarOpen(true)}
            className="rounded p-1 hover:bg-accent"
            aria-label="Avaa valikko"
          >
            <Menu className="h-5 w-5" />
          </button>
          <span className="text-sm font-semibold">{t('app.title')}</span>
        </div>
        <div className="p-4 md:p-6">
          <Outlet />
        </div>
      </main>
    </div>
  )
}
