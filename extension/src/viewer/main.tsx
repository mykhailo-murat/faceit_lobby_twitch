import { createRoot } from 'react-dom/client'
import '../shared/styles/tokens.css'
import { createStatsApi } from './statsApi'
import { useStatsController } from './useStatsController'
import { DesktopRosterOverlay } from './DesktopRosterOverlay'
import { useViewerHostContext } from './hostContext'

const api = createStatsApi(import.meta.env.VITE_EBS_ORIGIN ??
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : ''))

function ViewerEntry() {
  const host = useViewerHostContext('desktop')
  const stats = useStatsController(api, host)
  return <DesktopRosterOverlay host={host} stats={stats} />
}

createRoot(document.getElementById('root')!).render(<ViewerEntry />)
