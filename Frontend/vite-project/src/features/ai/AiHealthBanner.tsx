import { Button } from '../../components/common/Button'
import type { AiHealthState } from './useAiHealth'

export function AiHealthBanner({ state, onRetry }: { state: AiHealthState; onRetry: () => void }) {
  if (state === 'checking') return <p className="ai-health-banner" role="status">Checking backend…</p>
  if (state === 'sarvam') return <p className="ai-health-banner ai-health-banner--connected" role="status">Backend reachable · Sarvam selected</p>
  if (state === 'demo') return <p className="ai-health-banner ai-health-banner--demo" role="status">Backend reachable · Demo mode (simulated)</p>
  return <div className="ai-health-banner ai-health-banner--error" role="alert"><span>The negotiation backend is not reachable. Messages are saved; translation and analysis can retry when it responds.</span><Button variant="secondary" type="button" onClick={onRetry}>Retry backend check</Button></div>
}
