import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { settingsApi, notificationsApi } from '@/lib/api'
import { useAuth } from '@/lib/auth'
import { formatDate } from '@/lib/utils'
import { Settings as SettingsIcon, UserPlus, Trash2, Building2 } from 'lucide-react'

export default function Settings() {
  const qc = useQueryClient()
  const { isAdmin } = useAuth()
  const { t } = useTranslation()

  const { data: settings, isLoading: settingsLoading } = useQuery({
    queryKey: ['settings'],
    queryFn: settingsApi.get,
  })

  const { data: users } = useQuery({
    queryKey: ['settings-users'],
    queryFn: settingsApi.users,
    enabled: isAdmin,
  })

  const [orgForm, setOrgForm] = useState({ name: '', municipality: '', contact_email: '' })
  const [editingOrg, setEditingOrg] = useState(false)
  const [newUser, setNewUser] = useState({ username: '', password: '', email: '', role: 'user' })
  const [showUserForm, setShowUserForm] = useState(false)
  const [notifMessage, setNotifMessage] = useState<string | null>(null)

  const { data: emailStatus } = useQuery({
    queryKey: ['email-status'],
    queryFn: notificationsApi.emailStatus,
    enabled: isAdmin,
  })

  const { data: recentNotifications } = useQuery({
    queryKey: ['recent-notifications'],
    queryFn: notificationsApi.recent,
    enabled: isAdmin,
  })

  const checkDeadlinesMutation = useMutation({
    mutationFn: notificationsApi.checkDeadlines,
    onSuccess: (data) => {
      setNotifMessage(data.message)
      qc.invalidateQueries({ queryKey: ['recent-notifications'] })
      setTimeout(() => setNotifMessage(null), 5000)
    },
    onError: (err) => {
      alert(t('common.error') + ': ' + (err as Error).message)
    },
  })

  const testEmailMutation = useMutation({
    mutationFn: notificationsApi.testEmail,
    onSuccess: (data) => {
      setNotifMessage(data.message)
      setTimeout(() => setNotifMessage(null), 5000)
    },
    onError: (err) => {
      alert(t('common.error') + ': ' + (err as Error).message)
    },
  })

  const updateOrgMutation = useMutation({
    mutationFn: (data: typeof orgForm) => settingsApi.update(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['settings'] })
      setEditingOrg(false)
    },
  })

  const createUserMutation = useMutation({
    mutationFn: (data: typeof newUser) => settingsApi.createUser(data),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['settings-users'] })
      setNewUser({ username: '', password: '', email: '', role: 'user' })
      setShowUserForm(false)
    },
    onError: (err) => {
      alert(t('common.error') + ': ' + (err as Error).message)
    },
  })

  function startEditOrg() {
    if (settings) {
      setOrgForm({
        name: settings.name,
        municipality: settings.municipality ?? '',
        contact_email: settings.contact_email,
      })
    }
    setEditingOrg(true)
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="flex items-center gap-3">
        <SettingsIcon className="h-6 w-6" />
        <h1 className="text-2xl font-bold">{t('settings.title')}</h1>
      </div>

      {/* Organisaatiotiedot */}
      <div className="rounded-lg border p-4">
        <div className="mb-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4 text-muted-foreground" />
            <h2 className="font-medium">{t('settings.organization')}</h2>
          </div>
          {isAdmin && !editingOrg && (
            <button
              onClick={startEditOrg}
              className="rounded-md border px-3 py-1.5 text-xs hover:bg-accent"
            >
              {t('common.edit')}
            </button>
          )}
        </div>

        {settingsLoading ? (
          <p className="text-sm text-muted-foreground">{t('common.loading')}</p>
        ) : editingOrg ? (
          <form
            onSubmit={(e) => {
              e.preventDefault()
              updateOrgMutation.mutate(orgForm)
            }}
            className="space-y-3"
          >
            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                {t('settings.org_name')}
              </label>
              <input
                value={orgForm.name}
                onChange={(e) => setOrgForm((f) => ({ ...f, name: e.target.value }))}
                className="w-full rounded-md border px-3 py-1.5 text-sm"
                required
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                {t('settings.municipality')}
              </label>
              <input
                value={orgForm.municipality}
                onChange={(e) => setOrgForm((f) => ({ ...f, municipality: e.target.value }))}
                className="w-full rounded-md border px-3 py-1.5 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-muted-foreground">
                {t('settings.contact_email')}
              </label>
              <input
                type="email"
                value={orgForm.contact_email}
                onChange={(e) => setOrgForm((f) => ({ ...f, contact_email: e.target.value }))}
                className="w-full rounded-md border px-3 py-1.5 text-sm"
              />
            </div>
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={updateOrgMutation.isPending}
                className="rounded-md bg-primary px-4 py-1.5 text-sm text-primary-foreground hover:opacity-90 disabled:opacity-50"
              >
                {updateOrgMutation.isPending ? t('common.saving') : t('common.save')}
              </button>
              <button
                type="button"
                onClick={() => setEditingOrg(false)}
                className="rounded-md border px-4 py-1.5 text-sm hover:bg-accent"
              >
                {t('common.cancel')}
              </button>
            </div>
          </form>
        ) : settings ? (
          <dl className="space-y-2 text-sm">
            <div className="flex gap-4">
              <dt className="w-32 text-muted-foreground">{t('settings.organization')}</dt>
              <dd className="font-medium">{settings.name}</dd>
            </div>
            <div className="flex gap-4">
              <dt className="w-32 text-muted-foreground">{t('settings.municipality')}</dt>
              <dd>{settings.municipality}</dd>
            </div>
            <div className="flex gap-4">
              <dt className="w-32 text-muted-foreground">{t('settings.contact_email')}</dt>
              <dd>{settings.contact_email || '—'}</dd>
            </div>
          </dl>
        ) : (
          <p className="text-sm text-muted-foreground">{t('settings.not_found')}</p>
        )}
      </div>

      {/* Käyttäjähallinta */}
      {isAdmin && (
        <div className="rounded-lg border p-4">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-medium">{t('settings.users')}</h2>
            <button
              onClick={() => setShowUserForm(!showUserForm)}
              className="inline-flex items-center gap-1 rounded-md bg-primary px-3 py-1.5 text-xs text-primary-foreground hover:opacity-90"
            >
              <UserPlus className="h-3.5 w-3.5" /> {t('settings.add_user')}
            </button>
          </div>

          {showUserForm && (
            <form
              onSubmit={(e) => {
                e.preventDefault()
                createUserMutation.mutate(newUser)
              }}
              className="mb-4 space-y-3 rounded-md bg-muted/50 p-3"
            >
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <input
                  placeholder={t('settings.username')}
                  value={newUser.username}
                  onChange={(e) => setNewUser((n) => ({ ...n, username: e.target.value }))}
                  className="rounded-md border px-3 py-1.5 text-sm"
                  required
                />
                <input
                  placeholder={t('settings.password')}
                  type="password"
                  value={newUser.password}
                  onChange={(e) => setNewUser((n) => ({ ...n, password: e.target.value }))}
                  className="rounded-md border px-3 py-1.5 text-sm"
                  required
                />
                <input
                  placeholder={t('settings.email')}
                  type="email"
                  value={newUser.email}
                  onChange={(e) => setNewUser((n) => ({ ...n, email: e.target.value }))}
                  className="rounded-md border px-3 py-1.5 text-sm"
                />
                <select
                  value={newUser.role}
                  onChange={(e) => setNewUser((n) => ({ ...n, role: e.target.value }))}
                  className="rounded-md border px-3 py-1.5 text-sm"
                >
                  <option value="user">{t('settings.role_user')}</option>
                  <option value="admin">{t('settings.role_admin')}</option>
                </select>
              </div>
              <button
                type="submit"
                disabled={createUserMutation.isPending}
                className="rounded-md bg-primary px-4 py-1.5 text-sm text-primary-foreground hover:opacity-90 disabled:opacity-50"
              >
                {createUserMutation.isPending ? t('settings.creating') : t('settings.create_user')}
              </button>
            </form>
          )}

          <div className="divide-y">
            {(users || []).map((u) => (
              <div key={u.username} className="flex items-center justify-between py-2">
                <div>
                  <span className="text-sm font-medium">{u.username}</span>
                  {u.email && (
                    <span className="ml-2 text-xs text-muted-foreground">{u.email}</span>
                  )}
                  <span className="ml-2 rounded bg-muted px-1.5 py-0.5 text-xs">{u.role}</span>
                </div>
                {u.role !== 'admin' && (
                  <button
                    onClick={() => {
                      if (confirm(t('settings.delete_user_confirm', { username: u.username }))) {
                        settingsApi
                          .deleteUser(u.username)
                          .then(() => qc.invalidateQueries({ queryKey: ['settings-users'] }))
                          .catch((err) => alert(t('common.error') + ': ' + (err as Error).message))
                      }
                    }}
                    className="rounded p-1 hover:bg-red-50"
                    title={t('common.delete')}
                  >
                    <Trash2 className="h-4 w-4 text-red-500" />
                  </button>
                )}
              </div>
            ))}
            {users?.length === 0 && (
              <p className="py-4 text-center text-sm text-muted-foreground">
                {t('settings.no_users')}
              </p>
            )}
          </div>
        </div>
      )}

      {/* Tietoa sovelluksesta */}
      <div className="rounded-lg border p-4 text-sm text-muted-foreground">
        <p>{t('settings.app_version')}</p>
        <p>{t('settings.app_desc')}</p>
        <p className="mt-1">
          <a href="/docs" target="_blank" rel="noopener" className="underline hover:text-foreground">
            {t('settings.api_docs')}
          </a>
        </p>
      </div>
    </div>
  )
}
