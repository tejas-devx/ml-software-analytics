import { apiFetch } from './client'

export async function getHealth() {
  const data = await apiFetch('/health/')
  if (data?.status !== 'ok') {
    throw new Error('Unexpected response from the health endpoint.')
  }
  return data
}