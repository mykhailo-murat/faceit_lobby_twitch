import { createRoot } from 'react-dom/client'
import { ExtensionView } from '../shared/ui/ExtensionView'

createRoot(document.getElementById('root')!).render(
  <ExtensionView title="FACEIT channel configuration" />,
)
