import { useState } from 'react'
import { useRepositoryMetadata } from '../../repositories/SessionRepositoryProvider'
import { useOfflineRuntime } from './OfflineRuntimeProvider'
import { usePwa } from '../../pwa/PwaProvider'

export function ConnectionStatus() {
  const metadata = useRepositoryMetadata()
  const runtime = useOfflineRuntime()
  const pwa = usePwa()
  const [showMigrationNotice, setShowMigrationNotice] = useState(true)
  const backendStatus = runtime.checkingHealth ? 'Checking…' : runtime.aiReachable === true ? 'Reachable' : runtime.aiReachable === false ? 'Unavailable' : 'Not checked'
  const providerStatus = runtime.providerMode === 'demo'
    ? 'Demo mode · simulated'
    : runtime.providerMode === 'sarvam'
      ? runtime.providerObservation?.provider === 'sarvam'
        ? runtime.providerObservation.available ? 'Sarvam · last request succeeded' : 'Sarvam · last request failed'
        : 'Sarvam selected · checked on first AI request'
      : 'Unavailable until the backend responds'
  return <section className="connection-status" aria-label="Connection, AI and storage status">
    <div className="connection-status__line" role="status" aria-live="polite"><span>Internet</span><strong>{runtime.online ? 'Online' : 'Offline · typing and deal review remain available'}</strong></div>
    <div className="connection-status__line" role="status"><span>AI backend</span><strong>{backendStatus}</strong>{runtime.aiReachable !== true && <button type="button" onClick={runtime.retryHealth} disabled={runtime.checkingHealth}>{runtime.checkingHealth ? 'Checking…' : 'Retry backend check'}</button>}</div>
    <div className="connection-status__line" role="status"><span>AI provider</span><strong>{providerStatus}</strong></div>
    {runtime.providerMode === 'sarvam' && runtime.providerObservation?.provider === 'sarvam' && !runtime.providerObservation.available && <p className="connection-status__detail" role="status">The last Sarvam request failed{runtime.providerObservation.errorCode ? `: ${providerFailureMessage(runtime.providerObservation.errorCode)}` : ''}. Your message remains saved; retry the AI action when ready.</p>}
    <p role="status">{pwa.supported ? (pwa.ready ? 'Ready to use offline' : 'Not yet available offline. Open the app once with internet.') : 'Offline use is not available on this connection.'}</p>
    {metadata.notice ? <p role="status">{metadata.notice}</p> : metadata.kind === 'indexeddb' && <p role="status">{metadata.persist === 'granted' ? 'Saved on this device.' : 'Saved on this device. The browser may clear it if storage runs low.'}</p>}
    {metadata.migrationError && <p role="status">Older negotiations could not be imported. They remain in this browser&apos;s old storage.</p>}
    {!runtime.online && runtime.waitingCount > 0 && !runtime.syncing && <p role="status">{runtime.waitingCount} {runtime.waitingCount === 1 ? 'item is' : 'items are'} waiting for internet.</p>}
    {runtime.syncing && <p role="status" aria-live="polite">Sending {runtime.syncing.current} of {runtime.syncing.total}…</p>}
    {metadata.migration && showMigrationNotice && <p className="migration-notice" role="status">{metadata.migration.skipped} older {metadata.migration.skipped === 1 ? 'negotiation could' : 'negotiations could'} not be restored. They are still stored in this browser&apos;s old storage. <button type="button" aria-label="Dismiss migration notice" onClick={() => setShowMigrationNotice(false)}>Dismiss</button></p>}
    {pwa.updateWaiting && <div className="pwa-update-banner" role="status"><span>A new version is ready. Reload when you finish the current negotiation.</span><button type="button" onClick={pwa.reloadToUpdate}>Reload now</button></div>}
  </section>
}

function providerFailureMessage(errorCode: string): string {
  if (errorCode === 'timeout') return 'it timed out'
  if (errorCode === 'ai_rate_limited') return 'the provider is rate limiting requests'
  if (errorCode === 'ai_auth_error') return 'provider credentials were rejected'
  if (errorCode === 'ai_bad_response') return 'the provider response was not understood'
  return 'the provider is unavailable'
}
