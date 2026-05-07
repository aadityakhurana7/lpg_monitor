import { useState, useEffect, useCallback } from 'react'
import { fetchReadings, fetchAlerts, fetchHealth } from './api'

export function useData(refreshInterval = 5000, n = 60) {
  const [readings, setReadings]   = useState([])
  const [alerts, setAlerts]       = useState([])
  const [prediction, setPrediction] = useState(null)
  const [apiOnline, setApiOnline] = useState(null)
  const [loading, setLoading]     = useState(true)
  const [lastUpdated, setLastUpdated] = useState(null)

  const poll = useCallback(async () => {
    try {
      const online = await fetchHealth()
      setApiOnline(online)
      if (!online) return

      const [rdgs, alertData] = await Promise.all([
        fetchReadings(n),
        fetchAlerts(n),
      ])

      setReadings(rdgs)
      setAlerts(alertData.alerts || [])
      setPrediction(alertData.prediction || null)
      setLastUpdated(new Date())
    } catch (e) {
      setApiOnline(false)
    } finally {
      setLoading(false)
    }
  }, [n])

  useEffect(() => {
    poll()
    const id = setInterval(poll, refreshInterval)
    return () => clearInterval(id)
  }, [poll, refreshInterval])

  const latest = readings[readings.length - 1] || null
  const prev   = readings[readings.length - 2] || null

  return { readings, alerts, prediction, apiOnline, loading, lastUpdated, latest, prev }
}
