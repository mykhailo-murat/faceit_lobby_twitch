import { createRoot } from 'react-dom/client'
import '../shared/styles/tokens.css'
import { createStatsApi } from './statsApi'
import { useStatsController } from './useStatsController'
import { useViewerHostContext } from './hostContext'
import { MobileRosterView } from './MobileRosterView'

const api = createStatsApi(import.meta.env.VITE_EBS_ORIGIN ??
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : ''))

function MobileEntry() {
  const host = useViewerHostContext('mobile')
  const stats = useStatsController(api, host)
  return <MobileRosterView host={host} stats={stats} />
}

createRoot(document.getElementById('root')!).render(<MobileEntry />)
