import { createRoot } from 'react-dom/client'
import '../shared/styles/tokens.css'
import { createRosterApi } from './api'
import { useViewerHostContext } from './hostContext'
import { MobileRosterView } from './MobileRosterView'
import { useRosterController } from './useRosterController'

const api = createRosterApi(import.meta.env.VITE_EBS_ORIGIN ??
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : ''))

function MobileEntry() {
  const host = useViewerHostContext('mobile')
  const state = useRosterController(api, host)
  return <MobileRosterView host={host} state={state} />
}

createRoot(document.getElementById('root')!).render(<MobileEntry />)
