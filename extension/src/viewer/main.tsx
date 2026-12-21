import { createRoot } from 'react-dom/client'
import '../shared/styles/tokens.css'
import { useViewerHostContext } from './hostContext'

function ViewerEntry() {
  useViewerHostContext('desktop')
  return null
}

createRoot(document.getElementById('root')!).render(<ViewerEntry />)
