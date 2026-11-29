import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './components/layout/AppLayout'
import CsvAnalysis from './pages/CsvAnalysis'
import Dashboard from './pages/Dashboard'
import LandingPage from './pages/LandingPage'
import ProjectInput from './pages/ProjectInput'
import ProjectMetricsView from './pages/ProjectMetricsView'
import ReportsHub from './pages/ReportsHub'
import RiskPrediction from './pages/RiskPrediction'

export default function App() {
  return (
    <Routes>
      {/* Standalone Landing Page (Without Workspace Sidebar) */}
      <Route path="/" element={<LandingPage />} />

      {/* Analytics Workspace (With AppLayout Sidebar) */}
      <Route element={<AppLayout />}>
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="projects" element={<ProjectInput />} />
        <Route path="projects/:id/metrics" element={<ProjectMetricsView />} />
        <Route path="predict" element={<RiskPrediction />} />
        <Route path="analysis" element={<CsvAnalysis />} />
        <Route path="reports" element={<ReportsHub />} />
        <Route path="evaluation" element={<Navigate to="/dashboard" replace />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}