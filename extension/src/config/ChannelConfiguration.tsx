import { useCallback, useEffect, useRef, useState } from 'react'
import { ExtensionView } from '../shared/ui/ExtensionView'
import { ApiError, type ChannelApi, type ChannelLink, type Preview } from './api'
import type { AuthorizationContext } from './twitchAuthorization'
import { ProfileSearchForm } from './ProfileSearchForm'
import { ProfileSummary } from './ProfileSummary'
import { StatusNotice } from './StatusNotice'
import styles from './ChannelConfiguration.module.css'

const title = 'FACEIT channel configuration'
const enrollment = 'Live match tracking during testing requires manual enrollment.'
const freshSelection = 'Search again to select a current profile.'

type Props = { api: ChannelApi; authorization: AuthorizationContext | null | undefined }
type Phase = 'loading' | 'ready' | 'loadError' | 'invalid' | 'denied'

function lookupMessage(error: unknown): string {
  const code = error instanceof ApiError ? error.code : ''
  switch (code) {
    case 'channel_links.invalid_nickname': return 'Enter a valid FACEIT nickname.'
    case 'channel_links.invalid_request': return 'Could not submit search. Check the nickname and try again.'
    case 'channel_links.profile_not_found': return 'No FACEIT profile found for this nickname.'
    case 'channel_links.provider_invalid_response': return 'FACEIT returned unusable profile data. Try again.'
    case 'channel_links.provider_timeout': return 'FACEIT check timed out. Try again.'
    case 'channel_links.rate_limit_exceeded': return 'Too many checks for this channel. Try again in ' +
      ((error as ApiError).retryAfter ?? 60) + ' seconds.'
    case 'channel_links.provider_rate_limited': return 'FACEIT is limiting checks. Try again later.' +
      ((error as ApiError).retryAfter !== undefined ? ' Retry in ' + (error as ApiError).retryAfter + ' seconds.' : '')
    default: return 'FACEIT verification is temporarily unavailable. Try again.'
  }
}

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
  const [editing, setEditing] = useState(false)
  const [nickname, setNickname] = useState('')
  const [preview, setPreview] = useState<Preview | null>(null)
  const [lookupPending, setLookupPending] = useState(false)
  const [searchError, setSearchError] = useState('')
  const [retryAt, setRetryAt] = useState<number | null>(null)
  const auth = useRef(authorization)
  const lastReadToken = useRef('')
  const generation = useRef(0)
  const lookupGeneration = useRef(0)
  const inputRef = useRef<HTMLInputElement>(null)
  const changeRef = useRef<HTMLButtonElement>(null)

  useEffect(() => { auth.current = authorization }, [authorization])

  const clearSelection = useCallback(() => {
    lookupGeneration.current++
    setPreview(null)
    setLookupPending(false)
    setSearchError('')
  }, [])

  const deny = useCallback((error: unknown) => {
    if (error instanceof ApiError && (error.code === 'channel_links.invalid_token' ||
        error.code === 'channel_links.access_denied')) {
      generation.current++
      clearSelection()
      setLink(null)
      setEditing(false)
      setNickname('')
      setRetryAt(null)
      setPhase(error.code === 'channel_links.invalid_token' ? 'invalid' : 'denied')
      return true
    }
    return false
  }, [clearSelection])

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
  }, [api, deny])

  useEffect(() => {
    void load()
    return () => { generation.current++; lookupGeneration.current++ }
  }, [load])

  useEffect(() => {
    if ((phase === 'invalid' || phase === 'denied') && lastReadToken.current !== authorization.token)
      void load()
  }, [phase, authorization.token, load])

  useEffect(() => {
    if (editing) inputRef.current?.focus()
  }, [editing])

  useEffect(() => {
    if (!preview?.cs2_eligible) return
    const timer = window.setTimeout(() => {
      clearSelection()
      setSearchError(freshSelection)
      inputRef.current?.focus()
    }, Math.max(0, Date.parse(preview.preview_expires_at) - Date.now()))
    return () => window.clearTimeout(timer)
  }, [preview, clearSelection])

  useEffect(() => {
    if (retryAt === null) return
    const timer = window.setTimeout(() => setRetryAt(null), Math.max(0, retryAt - Date.now()))
    return () => window.clearTimeout(timer)
  }, [retryAt])

  async function search() {
    clearSelection()
    const trimmed = nickname.trim()
    if (!trimmed) {
      setSearchError('Enter a valid FACEIT nickname.')
      inputRef.current?.focus()
      return
    }
    const id = ++lookupGeneration.current
    const current = auth.current
    lastReadToken.current = current.token
    setLookupPending(true)
    try {
      const result = await api.preview(current, trimmed)
      if (id !== lookupGeneration.current) return
      if (result.cs2_eligible && Date.parse(result.preview_expires_at) <= Date.now()) {
        setSearchError(freshSelection)
        return
      }
      setPreview(result)
    } catch (error) {
      if (id !== lookupGeneration.current) return
      if (deny(error)) return
      setSearchError(lookupMessage(error))
      if (error instanceof ApiError && error.retryAfter !== undefined)
        setRetryAt(Date.now() + error.retryAfter * 1000)
    } finally {
      if (id === lookupGeneration.current) setLookupPending(false)
    }
  }

  function cancelChange() {
    clearSelection()
    setNickname('')
    setEditing(false)
    changeRef.current?.focus()
  }

  if (phase === 'invalid' || phase === 'denied') return <AuthorizationNotice invalid={phase === 'invalid'} />
  if (phase === 'loading') return <StatusNotice>Loading channel configuration…</StatusNotice>
  if (phase === 'loadError') return <>
    <StatusNotice error>Could not load channel configuration. Try again.</StatusNotice>
    <button onClick={() => void load()}>Retry</button>
  </>

  return <>
    {link ? <section className={styles.section} aria-label="Linked FACEIT profile">
      <h2>Linked FACEIT profile</h2>
      <ProfileSummary profile={link} />
      <StatusNotice>{enrollment}</StatusNotice>
      <div className={styles.actions}>
        <button ref={changeRef} onClick={() => { clearSelection(); setEditing(true) }}>Change profile</button>
      </div>
    </section> : <StatusNotice>No FACEIT profile linked.</StatusNotice>}
    {(!link || editing) && <section className={styles.section} aria-label={link ? 'Change profile' : 'Link profile'}>
      {link && <h2>Change profile</h2>}
      <ProfileSearchForm nickname={nickname} onChange={value => { clearSelection(); setNickname(value) }}
        onSearch={() => void search()} error={searchError} pending={lookupPending}
        disabled={false} retryBlocked={retryAt !== null} inputRef={inputRef} />
      {preview && <section className={styles.preview} aria-label="Profile preview">
        <h2>Profile preview</h2>
        <ProfileSummary profile={preview.profile} />
        <StatusNotice error={!preview.cs2_eligible}>{preview.cs2_eligible
          ? 'CS2 account linked' : 'A linked CS2 account is required.'}</StatusNotice>
        <div className={styles.actions}>
          <button disabled={!preview.cs2_eligible}>Confirm profile</button>
          <button onClick={() => { clearSelection(); inputRef.current?.focus() }}>Cancel</button>
        </div>
      </section>}
      {link && <button onClick={cancelChange}>Cancel change</button>}
    </section>}
  </>
}
