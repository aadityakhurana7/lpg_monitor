const BASE = '/api'

export async function fetchReadings(n = 60) {
  const res = await fetch(`${BASE}/data?n=${n}`)
  if (!res.ok) throw new Error('Failed to fetch readings')
  return res.json()
}

export async function fetchAlerts(n = 60) {
  const res = await fetch(`${BASE}/alerts?n=${n}`)
  if (!res.ok) throw new Error('Failed to fetch alerts')
  return res.json()
}

export async function fetchHealth() {
  const res = await fetch(`${BASE}/health`)
  return res.ok
}

export async function postReading(data) {
  const res = await fetch(`${BASE}/data`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) throw new Error('Failed to post reading')
  return res.json()
}
