import { useLayoutEffect, useRef, useState } from 'react'
import { RosterApiError } from './api'
import type { ViewerHostContext } from './hostContext'
import type { Position, Publication, Published, SelectedTeam, StatsApi } from './statsApi'

type View = {
  publication: Publication | null
  team: SelectedTeam | null
  selected: Position | null
  error: string | null
  revision: number
}

const initial: View = { publication: null, team: null, selected: null, error: null, revision: 0 }
function identity(pub: Publication | null) {
  return pub && pub.state !== 'absent' ? JSON.stringify([pub.link_token, pub.faceit_match_id, pub.generation]) : null
}

export function useStatsController(api: StatsApi, host: ViewerHostContext) {
  const [view, show] = useState(initial)
  const action = useRef<(position: Position | null) => void>(() => {})
  const { channelId, role, token, expiresAt } = host.authorization ?? {}
  useLayoutEffect(() => {
    let current = { ...initial }
    let active = true
    let timer: ReturnType<typeof setTimeout>
    let expiry: ReturnType<typeof setTimeout>
    let demoExpiry: ReturnType<typeof setTimeout>
    let polling: AbortController | undefined
    let selection: AbortController | undefined
    let retryAt = 0
    const cache = new Map<Position, SelectedTeam>()
    function update(patch: Partial<View>) {
      current = { ...current, ...patch }
      show(current)
    }
    function reset(pub: Publication | null, error: string | null = null) {
      selection?.abort()
      clearTimeout(demoExpiry)
      cache.clear()
      if (pub?.state === 'published' && pub.demo_expires_at_ms) {
        const remaining = pub.demo_expires_at_ms - Date.now()
        if (remaining <= 0) pub = null
        else demoExpiry = setTimeout(() => reset(null), remaining)
      }
      update({ ...initial, publication: pub, error, revision: current.revision + 1 })
    }
    reset(null)
    if (!host.visible || !channelId || !role || !token) return
    const context = { channelId, role, token, expiresAt }
    function stop() {
      active = false
      clearTimeout(timer)
      clearTimeout(expiry)
      clearTimeout(demoExpiry)
      polling?.abort()
      selection?.abort()
      action.current = () => {}
    }
    function checkExpiry() {
      if (!active || expiresAt === undefined) return
      const remaining = expiresAt - Date.now()
      if (remaining > 0) {
        expiry = setTimeout(checkExpiry, Math.min(remaining, 2_147_483_647))
        return
      }
      stop()
      reset(null, 'invalid_token')
    }
    function failure(error: unknown) {
      if (error instanceof RosterApiError) {
        if (['access_denied', 'invalid_token', 'authorization_unavailable'].includes(error.code)) {
          // An earlier publication must not restore a context rejected by the team read.
          polling?.abort()
          reset(null, error.code)
          return
        }
        if (error.retryAfterMs) retryAt = Math.max(retryAt, Date.now() + error.retryAfterMs)
      }
      update({ error: 'unavailable' })
    }
    async function load(pub: Published, position: Position) {
      const controller = new AbortController()
      selection = controller
      const timeout = setTimeout(() => controller.abort(), 3000)
      try {
        const team = await api.team(context, pub, position, controller.signal)
        if (!active || selection !== controller || controller.signal.aborted) return
        cache.set(position, team)
        update({ team, error: null })
      } catch (error) {
        if (active && selection === controller && current.selected === position) failure(error)
      } finally {
        clearTimeout(timeout)
        if (selection === controller) selection = undefined
      }
    }
    action.current = position => {
      if (!active || current.selected === position) return
      selection?.abort()
      selection = undefined
      const pub = current.publication
      if (!position || pub?.state !== 'published') {
        update({ selected: null, team: null })
        return
      }
      const team = cache.get(position) ?? null
      update({ selected: position, team, error: null })
      if (!team && Date.now() >= retryAt) void load(pub, position)
    }
    async function poll() {
      const wait = retryAt - Date.now()
      if (wait > 0) {
        timer = setTimeout(poll, wait)
        return
      }
      const controller = new AbortController()
      polling = controller
      const timeout = setTimeout(() => {
        if (controller.signal.aborted) return
        controller.abort()
        failure(new Error('Publication deadline exceeded'))
      }, 3000)
      const start = Date.now()
      try {
        const pub = await api.publication(context, controller.signal)
        if (!active || controller.signal.aborted) return
        if (identity(current.publication) !== identity(pub) || pub.state !== 'published') reset(pub)
        else update({ publication: pub, error: null })
        if (pub.state === 'published' && current.selected && !current.team && !selection && Date.now() >= retryAt) {
          void load(pub, current.selected)
        }
      } catch (error) {
        if (active && !controller.signal.aborted) failure(error)
      } finally {
        clearTimeout(timeout)
        polling = undefined
        if (active) timer = setTimeout(poll, Math.max(0, start + 3000 - Date.now(), retryAt - Date.now()))
      }
    }
    checkExpiry()
    if (active) void poll()
    return stop
  }, [api, host.visible, channelId, role, token, expiresAt])
  return { ...view, select: (position: Position | null) => action.current(position) }
}

export type StatsView = ReturnType<typeof useStatsController>
