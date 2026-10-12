import { Navigate, Route, Routes } from 'react-router-dom'
import AppLayout from './components/layout/AppLayout'
import PlaceholderPage from './pages/PlaceholderPage'

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route
          index
          element={
            <PlaceholderPage
              title="Dashboard"
              description="Summary of the most recent analysis."
              buildStep="step F4"
              dependency="It summarises the latest CSV analysis, so it follows the CSV Analysis page."
            />
          }
        />
        <Route
          path="predict"
          element={
            <PlaceholderPage
              title="Risk Prediction"
              description="Score a single module from its 18 software metrics."
              buildStep="step F2"
              dependency="It uses the existing prediction endpoint, so no backend work is needed."
            />
          }
        />
        <Route
          path="analysis"
          element={
            <PlaceholderPage
              title="CSV Analysis"
              description="Upload a CSV of module metrics and review risk scores for every module."
              buildStep="step F3"
              dependency="It needs the batch-prediction endpoint (step B1) first."
            />
          }
        />
        <Route
          path="evaluation"
          element={
            <PlaceholderPage
              title="Model Evaluation"
              description="Cross-validation and independent test results for each model."
              buildStep="step F5"
              dependency="It shows recorded results only. The Random Forest and XGBoost artifact check comes first."
            />
          }
        />
        <Route
          path="reports"
          element={
            <PlaceholderPage
              title="Reports"
              description="Export a summary of an analysis and the model it used."
              buildStep="step F6"
              dependency="It is built from the latest CSV analysis."
            />
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}