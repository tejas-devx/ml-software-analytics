import { apiFetch } from './client'

/** POST /api/metrics/predict/  ->  { risk_score, threshold, risk_class, model } */
export function predictRisk(metrics) {
  return apiFetch('/metrics/predict/', { method: 'POST', body: metrics })
}

/** POST /api/metrics/predict-batch/  ->  { summary, modules } */
export function predictBatch(payload) {
  return apiFetch('/metrics/predict-batch/', { method: 'POST', body: payload })
}