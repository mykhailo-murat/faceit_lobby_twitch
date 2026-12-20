import { useCallback, useEffect, useRef, useState } from 'react'
import { ExtensionView } from '../shared/ui/ExtensionView'
import { ApiError, type ChannelApi, type ChannelLink } from './api'
import type { AuthorizationContext } from './twitchAuthorization'
import { ProfileSummary } from './ProfileSummary'
import { StatusNotice } from './StatusNotice'
import styles from './ChannelConfiguration.module.css'

const title = 'FACEIT channel configuration'
const enrollment = 'Live match tracking during testing requires manual enrollment.'

type Props = { api: ChannelApi; authorization: AuthorizationContext | null | undefined }
type Phase = 'loading' | 'ready' | 'loadError' | 'invalid' | 'denied'

function AuthorizationNotice({ invalid = false }: { invalid?: boolean }) {
  return <StatusNotice error>{invalid
    ? <>Twitch authorization unavailable. Reopen the extension configuration to try again.</>
    : <>Configuration access denied. Only the Twitch channel owner can configure the FACEIT profile.</>}
  </StatusNotice>
}

export function ChannelConfiguration({ api, authorization }: Props) {
  return (
    <ExtensionView title={title}>
      <div className={styles.configuration}>
        {authorization === undefined ? <StatusNotice>Checking Twitch authorization…</StatusNotice>
          : authorization === null ? <AuthorizationNotice invalid />
          : authorization.role !== 'broadcaster' ? <AuthorizationNotice />
          : <OwnerConfiguration key={authorization.channelId} api={api} authorization={authorization} />}
      </div>
    </ExtensionView>
  )
}

function OwnerConfiguration({ api, authorization }: { api: ChannelApi; authorization: AuthorizationContext }) {
  const [phase, setPhase] = useState<Phase>('loading')
  const [link, setLink] = useState<ChannelLink | null>(null)
  const auth = useRef(authorization)
  const lastReadToken = useRef('')
  const generation = useRef(0)

  useEffect(() => { auth.current = authorization }, [authorization])

  const deny = (error: unknown) => {
    if (error instanceof ApiError && (error.code === 'channel_links.invalid_token' ||
        error.code === 'channel_links.access_denied')) {
      setLink(null)
      setPhase(error.code === 'channel_links.invalid_token' ? 'invalid' : 'denied')
      return true
    }
    return false
  }

  const load = useCallback(async () => {
    const id = ++generation.current
    const current = auth.current
    lastReadToken.current = current.token
    setPhase('loading')
    try {
      const state = await api.read(current)
      if (id !== generation.current) return
      setLink(state.link)
      setPhase('ready')
    } catch (error) {
      if (id !== generation.current) return
      if (!deny(error)) setPhase('loadError')
    }
  }, [api])

  useEffect(() => {
    void load()
    return () => { generation.current++ }
  }, [load])

  useEffect(() => {
    if ((phase === 'invalid' || phase === 'denied') && lastReadToken.current !== authorization.token)
      void load()
  }, [phase, authorization.token, load])

  if (phase === 'invalid' || phase === 'denied') return <AuthorizationNotice invalid={phase === 'invalid'} />
  if (phase === 'loading') return <StatusNotice>Loading channel configuration…</StatusNotice>
  if (phase === 'loadError') return <>
    <StatusNotice error>Could not load channel configuration. Try again.</StatusNotice>
    <button onClick={() => void load()}>Retry</button>
  </>
  return link
    ? <section className={styles.section} aria-label="Linked FACEIT profile">
      <h2>Linked FACEIT profile</h2>
      <ProfileSummary profile={link} />
      <StatusNotice>{enrollment}</StatusNotice>
    </section>
    : <StatusNotice>No FACEIT profile linked.</StatusNotice>
}
