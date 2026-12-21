import { createRoot } from 'react-dom/client'
import '../shared/styles/tokens.css'
import { createRosterApi } from './api'
import { DesktopRosterOverlay } from './DesktopRosterOverlay'
import { useViewerHostContext } from './hostContext'
import { useRosterController } from './useRosterController'

const api = createRosterApi(import.meta.env.VITE_EBS_ORIGIN ??
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : ''))

function ViewerEntry() {
  const host = useViewerHostContext('desktop')
  const state = useRosterController(api, host)
  return <DesktopRosterOverlay host={host} state={state} />
}

createRoot(document.getElementById('root')!).render(<ViewerEntry />)
