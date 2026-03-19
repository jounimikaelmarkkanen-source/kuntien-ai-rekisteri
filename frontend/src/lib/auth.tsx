import { createContext, useContext, useState, useEffect, type ReactNode } from 'react'
import type { User } from '@/types'
import { authApi } from '@/lib/api'

interface AuthContextValue {
  user: User | null
  isLoading: boolean
  isAdmin: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('air_token')
    if (!token) {
      setIsLoading(false)
      return
    }
    authApi
      .me()
      .then((u) => setUser(u as User))
      .catch(() => localStorage.removeItem('air_token'))
      .finally(() => setIsLoading(false))
  }, [])

  async function login(username: string, password: string) {
    const res = await authApi.login(username, password)
    localStorage.setItem('air_token', res.access_token)
    const me = await authApi.me()
    setUser(me as User)
  }

  function logout() {
    localStorage.removeItem('air_token')
    setUser(null)
    window.location.href = '/login'
  }

  return (
    <AuthContext.Provider
      value={{ user, isLoading, isAdmin: user?.role === 'admin', login, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
