import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { aiClient, type ProviderObservation } from '../../services/aiClient'
import type { AIProviderName } from '../../types/analysis'
import { useSessionRepository } from '../../repositories/SessionRepositoryProvider'
import { pendingSyncWork } from '../../persistence/syncQueue'
import { runPendingSync, type SyncProgress } from '../../persistence/syncRunner'

interface OfflineRuntimeState {
  online: boolean
  aiReachable: boolean | null
  checkingHealth: boolean
  providerMode: AIProviderName | null
  providerObservation: ProviderObservation | null
  syncing: SyncProgress | null
  waitingCount: number
  retryHealth: () => void
}
const OfflineRuntimeContext = createContext<OfflineRuntimeState | null>(null)

export function OfflineRuntimeProvider({ children }: { children: ReactNode }) {
  const repository = useSessionRepository()
  const [online, setOnline] = useState(() => navigator.onLine)
  const [aiReachable, setAiReachable] = useState<boolean | null>(null)
  const [checkingHealth, setCheckingHealth] = useState(false)
  const [providerMode, setProviderMode] = useState<AIProviderName | null>(null)
  const [providerObservation, setProviderObservation] = useState<ProviderObservation | null>(null)
  const [syncing, setSyncing] = useState<SyncProgress | null>(null)
  const [waitingCount, setWaitingCount] = useState(0)
  const runRef = useRef(false)
  const previousUnreachable = useRef(false)
  const refreshWaiting = useCallback(async () => {
    const result = await repository.list()
    if (result.success) setWaitingCount(pendingSyncWork(result.value).length)
  }, [repository])
  const runSync = useCallback(async () => {
    if (runRef.current || !navigator.onLine) { await refreshWaiting(); return }
    runRef.current = true
    try { await runPendingSync(repository, setSyncing) }
    finally { runRef.current = false; await refreshWaiting() }
  }, [repository, refreshWaiting])
  const checkHealth = useCallback(async () => {
    setCheckingHealth(true)
    try {
      const health = await aiClient.getHealth()
      setAiReachable(true)
      setProviderMode(health.mode)
      if (previousUnreachable.current) window.dispatchEvent(new Event('bhashini:ai-reachable'))
      previousUnreachable.current = false
    } catch {
      setAiReachable(false)
      setProviderMode(null)
      previousUnreachable.current = true
    } finally { setCheckingHealth(false) }
  }, [])
  const retryHealth = useCallback(() => { void checkHealth() }, [checkHealth])

  useEffect(() => {
    const handleOffline = () => { setOnline(false); void refreshWaiting() }
    const handleOnline = () => { setOnline(true); void checkHealth(); void runSync() }
    const handleReachable = () => { void runSync() }
    const handleSyncNeeded = () => { if (navigator.onLine) void runSync() }
    const handleHealthCheckNeeded = () => { void checkHealth() }
    const handleProviderObservation = (event: Event) => {
      const observation = (event as CustomEvent<ProviderObservation>).detail
      if (observation) setProviderObservation(observation)
    }
    window.addEventListener('offline', handleOffline)
    window.addEventListener('online', handleOnline)
    window.addEventListener('bhashini:ai-reachable', handleReachable)
    window.addEventListener('bhashini:sync-needed', handleSyncNeeded)
    window.addEventListener('bhashini:health-check-needed', handleHealthCheckNeeded)
    window.addEventListener('bhashini:provider-observation', handleProviderObservation)
    void checkHealth()
    void refreshWaiting()
    void runSync()
    return () => {
      window.removeEventListener('offline', handleOffline)
      window.removeEventListener('online', handleOnline)
      window.removeEventListener('bhashini:ai-reachable', handleReachable)
      window.removeEventListener('bhashini:sync-needed', handleSyncNeeded)
      window.removeEventListener('bhashini:health-check-needed', handleHealthCheckNeeded)
      window.removeEventListener('bhashini:provider-observation', handleProviderObservation)
    }
  }, [checkHealth, refreshWaiting, runSync])

  return <OfflineRuntimeContext.Provider value={{ online, aiReachable, checkingHealth, providerMode, providerObservation, syncing, waitingCount, retryHealth }}>{children}</OfflineRuntimeContext.Provider>
}

export function useOfflineRuntime(): OfflineRuntimeState {
  const value = useContext(OfflineRuntimeContext)
  if (!value) throw new Error('OfflineRuntimeProvider is missing.')
  return value
}
