import { useCallback, useEffect, useRef, useState } from 'react'
import { ExtensionView } from '../shared/ui/ExtensionView'
import { ApiError, type ChannelApi, type ChannelLink, type Preview } from './api'
import type { AuthorizationContext } from './twitchAuthorization'
import { DemoControls } from './DemoControls'
import { ProfileSearchForm } from './ProfileSearchForm'
import { ProfileSummary } from './ProfileSummary'
import { StatusNotice } from './StatusNotice'
import { UnlinkConfirmationDialog } from './UnlinkConfirmationDialog'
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

type RetryRestriction = { until: number; message: string }

function restrictionFor(error: unknown): RetryRestriction | null {
  if (!(error instanceof ApiError)) return null
  if (error.code !== 'channel_links.rate_limit_exceeded' && error.code !== 'channel_links.provider_rate_limited')
    return null
  const seconds = error.retryAfter ?? (error.code === 'channel_links.rate_limit_exceeded' ? 60 : 0)
  if (!Number.isFinite(seconds) || seconds <= 0) return null
  return { until: Date.now() + seconds * 1000, message: lookupMessage(error) }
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
  const [retryRestriction, setRetryRestriction] = useState<RetryRestriction | null>(null)
  const [mutationPending, setMutationPending] = useState(false)
  const [unknownOutcome, setUnknownOutcome] = useState(false)
  const [actionNotice, setActionNotice] = useState('')
  const [actionError, setActionError] = useState(false)
  const [removal, setRemoval] = useState<ChannelLink | null>(null)
  const unlinkRef = useRef<HTMLButtonElement>(null)
  const restoreRemovalFocus = useRef(false)
  const [confirmationError, setConfirmationError] = useState('')
  const mutationLock = useRef(false)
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
    setConfirmationError('')
  }, [])

  const deny = useCallback((error: unknown) => {
    if (error instanceof ApiError && (error.code === 'channel_links.invalid_token' ||
        error.code === 'channel_links.access_denied')) {
      generation.current++
      clearSelection()
      setLink(null)
      setEditing(false)
      setNickname('')
      setRetryRestriction(null)
      setRemoval(null)
      setUnknownOutcome(false)
      setActionNotice('')
      mutationLock.current = false
      setMutationPending(false)
      setPhase(error.code === 'channel_links.invalid_token' ? 'invalid' : 'denied')
      return true
    }
    return false
  }, [clearSelection])

  const load = useCallback(async () => {
    const id = ++generation.current
    const current = auth.current
    lastReadToken.current = current.token
    clearSelection()
    setEditing(false)
    setNickname('')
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
  }, [api, deny, clearSelection])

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
    if (!preview?.cs2_eligible || mutationPending) return
    const timer = window.setTimeout(() => {
      clearSelection()
      setSearchError(freshSelection)
      inputRef.current?.focus()
    }, Math.max(0, Date.parse(preview.preview_expires_at) - Date.now()))
    return () => window.clearTimeout(timer)
  }, [preview, clearSelection, mutationPending])

  useEffect(() => {
    if (!retryRestriction) return
    let timer: number
    function releaseWhenDue() {
      const remaining = retryRestriction!.until - Date.now()
      if (remaining <= 0) setRetryRestriction(null)
      else timer = window.setTimeout(releaseWhenDue, Math.min(remaining, 2_147_483_647))
    }
    releaseWhenDue()
    return () => window.clearTimeout(timer)
  }, [retryRestriction])

  async function search() {
    if (mutationLock.current || retryRestriction) return
    setActionNotice('')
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
      const restriction = restrictionFor(error)
      if (restriction) setRetryRestriction(restriction)
      else setSearchError(lookupMessage(error))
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

  function finishUnknown() {
    setRemoval(null)
    mutationLock.current = false
    setMutationPending(false)
    clearSelection()
    setEditing(false)
    setNickname('')
    setActionNotice('')
    setUnknownOutcome(true)
    void load()
  }

  async function confirm() {
    if (mutationLock.current || !preview?.cs2_eligible || retryRestriction !== null) return
    const selected = preview
    if (Date.parse(selected.preview_expires_at) <= Date.now()) {
      clearSelection()
      setSearchError(freshSelection)
      return
    }
    const id = generation.current
    const current = auth.current
    lastReadToken.current = current.token
    mutationLock.current = true
    setMutationPending(true)
    setConfirmationError('')
    setActionNotice('')
    try {
      const state = await api.confirm(current, selected.profile.faceit_player_id, selected.preview_proof)
      if (id !== generation.current) return
      if (!state.link || state.link.faceit_player_id !== selected.profile.faceit_player_id) {
        finishUnknown()
        return
      }
      setLink(state.link)
      clearSelection()
      setNickname('')
      setEditing(false)
      setActionError(false)
      setActionNotice('Profile saved.')
    } catch (error) {
      if (id !== generation.current) return
      if (deny(error)) return
      if (!(error instanceof ApiError) || error.unknown) {
        finishUnknown()
        return
      }
      switch (error.code) {
        case 'channel_links.invalid_request':
        case 'channel_links.invalid_preview':
        case 'channel_links.preview_expired':
          clearSelection()
          setSearchError(freshSelection)
          break
        case 'channel_links.profile_not_found':
          clearSelection()
          setSearchError('This FACEIT profile could not be found. Search again.')
          break
        case 'channel_links.player_id_mismatch':
          clearSelection()
          setSearchError('FACEIT returned a different player identity. Search again.')
          break
        case 'channel_links.cs2_required':
          setPreview({ profile: selected.profile, cs2_eligible: false })
          break
        case 'channel_links.storage_write_failed':
          setConfirmationError('Could not save the profile. Try again.')
          break
        default:
          {
            const restriction = restrictionFor(error)
            if (restriction) setRetryRestriction(restriction)
            else setConfirmationError(lookupMessage(error))
          }
      }
    } finally {
      if (id === generation.current) {
        mutationLock.current = false
        setMutationPending(false)
      }
    }
  }

  useEffect(() => {
    if (!removal && restoreRemovalFocus.current && phase === 'ready') {
      restoreRemovalFocus.current = false
      if (link) unlinkRef.current?.focus()
      else inputRef.current?.focus()
    }
  }, [removal, link, phase])

  function openRemoval() {
    if (mutationLock.current || !link) return
    clearSelection()
    setEditing(false)
    setNickname('')
    setActionNotice('')
    restoreRemovalFocus.current = true
    setRemoval(link)
  }

  async function unlink() {
    if (mutationLock.current || !removal) return
    const selected = removal
    const id = generation.current
    const current = auth.current
    lastReadToken.current = current.token
    mutationLock.current = true
    setMutationPending(true)
    setActionNotice('')
    try {
      const state = await api.unlink(current, selected.faceit_player_id)
      if (id !== generation.current) return
      if (state.link !== null) { finishUnknown(); return }
      setLink(null)
      setRemoval(null)
      setActionError(false)
      setActionNotice('Profile unlinked.')
    } catch (error) {
      if (id !== generation.current) return
      if (deny(error)) return
      if (!(error instanceof ApiError) || error.unknown) { finishUnknown(); return }
      setRemoval(null)
      setActionError(true)
      if (error.code === 'channel_links.stale_unlink' && error.currentLink) {
        setLink(error.currentLink)
        setActionNotice('The linked profile has changed. Review the current profile before unlinking again.')
      } else {
        setActionNotice('Unlink failed. Confirm removal again to retry.')
      }
    } finally {
      if (id === generation.current) {
        mutationLock.current = false
        setMutationPending(false)
      }
    }
  }

  const resultNotice = unknownOutcome && <section className={styles.section}>
    <StatusNotice error>The previous operation result is unknown. Check the current channel configuration.</StatusNotice>
    <button disabled={phase === 'loading' || mutationPending || removal !== null} onClick={() => void load()}>Check again</button>
  </section>

  if (phase === 'invalid' || phase === 'denied') return <AuthorizationNotice invalid={phase === 'invalid'} />
  if (phase === 'loading' || phase === 'loadError') return <>
    {resultNotice}
    {unknownOutcome && link && <section className={styles.section}>
      <h2>Last known link</h2><ProfileSummary profile={link} />
    </section>}
    {phase === 'loading' ? <StatusNotice>Loading channel configuration…</StatusNotice>
      : <><StatusNotice error>{unknownOutcome
        ? 'Could not check current channel configuration. Try again.'
        : 'Could not load channel configuration. Try again.'}</StatusNotice>
      {!unknownOutcome && <button onClick={() => void load()}>Retry</button>}</>}
  </>

  return <>
    {resultNotice}
    {!removal && <DemoControls api={api} authorization={authorization} />}
    {retryRestriction && <StatusNotice error>{retryRestriction.message}</StatusNotice>}
    {actionNotice && <StatusNotice error={actionError}>{actionNotice}</StatusNotice>}
    {link ? <section className={styles.section} aria-label="Linked FACEIT profile">
      <h2>Linked FACEIT profile</h2>
      <ProfileSummary profile={link} />
      <StatusNotice>{enrollment}</StatusNotice>
      <div className={styles.actions}>
        <button ref={changeRef} disabled={mutationPending || removal !== null} onClick={() => { clearSelection(); setActionNotice(''); setEditing(true) }}>Change profile</button>
        <button ref={unlinkRef} disabled={mutationPending || removal !== null} onClick={openRemoval}>Unlink</button>
      </div>
    </section> : <StatusNotice>No FACEIT profile linked.</StatusNotice>}
    {(!link || editing) && !removal && <section className={styles.section} aria-label={link ? 'Change profile' : 'Link profile'}>
      {link && <h2>Change profile</h2>}
      <ProfileSearchForm nickname={nickname} onChange={value => { clearSelection(); setNickname(value) }}
        onSearch={() => void search()} onCancel={() => { clearSelection(); inputRef.current?.focus() }}
        error={searchError} pending={lookupPending}
        disabled={mutationPending} retryBlocked={retryRestriction !== null} inputRef={inputRef} />
      {preview && <section className={styles.preview} aria-label="Profile preview">
        <h2>Profile preview</h2>
        <ProfileSummary profile={preview.profile} />
        <StatusNotice error={!preview.cs2_eligible}>{preview.cs2_eligible
          ? 'CS2 account linked' : 'A linked CS2 account is required.'}</StatusNotice>
        {mutationPending && <StatusNotice>Verifying and saving…</StatusNotice>}
        {confirmationError && <StatusNotice error>{confirmationError}</StatusNotice>}
        <div className={styles.actions}>
          <button disabled={!preview.cs2_eligible || mutationPending || retryRestriction !== null} onClick={() => void confirm()}>Confirm profile</button>
          <button disabled={mutationPending} onClick={() => { clearSelection(); inputRef.current?.focus() }}>Cancel</button>
        </div>
      </section>}
      {link && <button disabled={mutationPending} onClick={cancelChange}>Cancel change</button>}
    </section>}
    {removal && <UnlinkConfirmationDialog profile={removal} pending={mutationPending}
      onCancel={() => { if (!mutationLock.current) setRemoval(null) }} onConfirm={() => void unlink()} />}
  </>
}
