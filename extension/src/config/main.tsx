import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { createChannelApi } from './api'
import { ChannelConfiguration } from './ChannelConfiguration'
import { subscribeToTwitchAuthorization, type AuthorizationContext } from './twitchAuthorization'

const api = createChannelApi(import.meta.env.VITE_EBS_ORIGIN ??
  (import.meta.env.DEV ? 'http://127.0.0.1:8000' : ''))

function ConfigurationEntry() {
  const [authorization, setAuthorization] = useState<AuthorizationContext | null>()
  useEffect(() => subscribeToTwitchAuthorization(window.Twitch?.ext, setAuthorization), [])
  return <ChannelConfiguration api={api} authorization={authorization} />
}

createRoot(document.getElementById('root')!).render(<ConfigurationEntry />)
