import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuth } from '@/lib/auth'
import Layout from '@/components/Layout'
import Login from '@/pages/Login'
import Dashboard from '@/pages/Dashboard'
import Systems from '@/pages/Systems'
import SystemForm from '@/pages/SystemForm'
import SystemDetail from '@/pages/SystemDetail'
import FriaList from '@/pages/FriaList'
import FriaWizard from '@/pages/FriaWizard'
import FriaReport from '@/pages/FriaReport'
import PreScreen from '@/pages/PreScreen'
import RiskClassifier from '@/pages/RiskClassifier'
import Calendar from '@/pages/Calendar'
import PublicRegister from '@/pages/PublicRegister'
import Settings from '@/pages/Settings'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth()
  if (isLoading) return <div className="flex h-screen items-center justify-center">Ladataan...</div>
  if (!user) return <Navigate to="/login" replace />
  return <>{children}</>
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { isAdmin, isLoading } = useAuth()
  if (isLoading) return <div className="flex h-screen items-center justify-center">Ladataan...</div>
  if (!isAdmin) return <Navigate to="/" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<PublicRegister />} />
      <Route path="/register/:id" element={<PublicRegister />} />

      <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
        <Route index element={<Dashboard />} />
        <Route path="systems" element={<Systems />} />
        <Route path="systems/new" element={<AdminRoute><SystemForm /></AdminRoute>} />
        <Route path="systems/:id" element={<SystemDetail />} />
        <Route path="systems/:id/edit" element={<AdminRoute><SystemForm /></AdminRoute>} />
        <Route path="prescreen" element={<PreScreen />} />
        <Route path="fria" element={<FriaList />} />
        <Route path="fria/new" element={<FriaWizard />} />
        <Route path="fria/:id" element={<FriaReport />} />
        <Route path="risk" element={<RiskClassifier />} />
        <Route path="calendar" element={<Calendar />} />
        <Route path="settings" element={<AdminRoute><Settings /></AdminRoute>} />
      </Route>
    </Routes>
  )
}
