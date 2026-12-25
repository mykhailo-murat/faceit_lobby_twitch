import { useLayoutEffect, useRef, useState } from 'react'
import { RosterApiError, type RosterApi, type RosterSnapshot } from './api'
import type { ViewerHostContext } from './hostContext'
import type { AuthorizationContext } from '../shared/twitchAuthorization'

const POLL_MS = 3000
const DEADLINE_MS = 3000
// Allow the specified 500 ms UI response budget before the hard provider grace deadline.
const GRACE_RENDER_BUDGET_MS = 500
type Timer = ReturnType<typeof setTimeout>
type Status = 'pending' | 'ready' | 'hidden' | 'invalid_authorization' | 'denied' | 'read_error' | 'rate_limited'

export type RosterControllerState = {
  status: Status
  snapshot: RosterSnapshot | null
  revision: number
}

type Flight = { controller: AbortController; startedAt: number; timer?: Timer }
const expiredSnapshot: RosterSnapshot = { state: 'temporarily_unavailable', roster: null, grace_remaining_ms: null }

function sameAuthorization(a: AuthorizationContext | null | undefined, b: AuthorizationContext | null | undefined) {
  return a === b || Boolean(a && b && a.channelId === b.channelId && a.role === b.role && a.token === b.token)
}

function identity(snapshot: RosterSnapshot | null): string | null {
  const roster = snapshot?.roster
  return roster ? JSON.stringify([roster.faceit_match_id, roster.linked_faceit_player_id]) : null
}

export class RosterController {
  private state: RosterControllerState = { status: 'pending', snapshot: null, revision: 0 }
  private host?: ViewerHostContext
  private poll?: Timer
  private graceTimer?: Timer
  private flight?: Flight
  private grace?: { key: string; deadline: number }
  private channel?: string
  private backoffUntil = 0
  private disposed = false

  constructor(private readonly api: RosterApi,
              private readonly onChange: (state: RosterControllerState) => void,
              private readonly now: () => number = () => performance.now()) {}

  updateHost(host: ViewerHostContext): void {
    if (this.disposed) return
    const previous = this.host
    this.host = host
    if (previous && previous.visible === host.visible && sameAuthorization(previous.authorization, host.authorization)) return

    this.cancel()
    if (host.authorization && host.authorization.channelId !== this.channel) {
      this.channel = host.authorization.channelId
      this.grace = undefined
      this.backoffUntil = 0
    }
    if (!host.visible) {
      this.publish('hidden', null, true)
    } else if (host.authorization === undefined) {
      this.publish('pending', null, true)
    } else if (!host.authorization || !['viewer', 'moderator', 'broadcaster'].includes(host.authorization.role)) {
      this.publish('invalid_authorization', null, true)
    } else {
      this.publish('pending', null, true)
      const delay = this.backoffUntil - this.now()
      if (delay > 0) this.schedule(delay)
      else this.start()
    }
  }

  private publish(status: Status, snapshot: RosterSnapshot | null, reset = false): void {
    const changed = identity(this.state.snapshot) !== identity(snapshot)
    this.state = { status, snapshot, revision: this.state.revision + Number(reset || changed) }
    this.onChange(this.state)
  }

  private cancel(): void {
    clearTimeout(this.poll)
    clearTimeout(this.graceTimer)
    if (this.flight) {
      clearTimeout(this.flight.timer)
      const obsolete = this.flight
      this.flight = undefined
      obsolete.controller.abort()
    }
    this.poll = undefined
    this.graceTimer = undefined
  }

  dispose(): void {
    this.disposed = true
    this.cancel()
  }

  private schedule(delay: number): void {
    clearTimeout(this.poll)
    if (!this.disposed && this.host?.visible && this.host.authorization) {
      this.poll = setTimeout(() => this.start(), Math.max(0, delay))
    }
  }

  private start(): void {
    const context = this.host?.authorization
    if (this.disposed || !this.host?.visible || !context || this.flight) return
    const backoff = this.backoffUntil - this.now()
    if (backoff > 0) {
      this.schedule(backoff)
      return
    }
    const flight: Flight = { controller: new AbortController(), startedAt: this.now() }
    this.flight = flight
    flight.timer = setTimeout(() => this.fail(flight, undefined, true), DEADLINE_MS)
    try {
      this.api.read(context, flight.controller.signal).then(
        snapshot => this.accept(flight, snapshot),
        error => this.fail(flight, error),
      )
    } catch (error) {
      this.fail(flight, error)
    }
  }

  private finish(flight: Flight): boolean {
    if (this.disposed || this.flight !== flight) return false
    clearTimeout(flight.timer)
    this.flight = undefined
    return true
  }

  private fail(flight: Flight, error?: unknown, abort = false): void {
    if (!this.finish(flight)) return
    if (abort) flight.controller.abort()
    clearTimeout(this.graceTimer)
    const code = error instanceof RosterApiError ? error.code : 'read_failed'
    if (code === 'invalid_token' || code === 'access_denied') {
      this.publish(code === 'invalid_token' ? 'invalid_authorization' : 'denied', null)
      return
    }
    if (code === 'roster_rate_limited') {
      const retry = error instanceof RosterApiError ? error.retryAfterMs ?? POLL_MS : POLL_MS
      this.backoffUntil = this.now() + retry
      this.publish('rate_limited', null)
    } else this.publish('read_error', null)
    this.schedule(Math.max(flight.startedAt + POLL_MS, this.backoffUntil) - this.now())
  }

  private accept(flight: Flight, snapshot: RosterSnapshot): void {
    if (this.flight !== flight || this.disposed) return
    if (this.now() - flight.startedAt >= DEADLINE_MS) {
      this.fail(flight, undefined, true)
      return
    }
    if (!this.finish(flight)) return
    clearTimeout(this.graceTimer)
    if (snapshot.state === 'available') {
      this.grace = undefined
    } else if (snapshot.roster && snapshot.grace_remaining_ms !== null) {
      const key = JSON.stringify([this.channel, identity(snapshot), snapshot.grace_started_at_ms])
      const inferred = flight.startedAt + snapshot.grace_remaining_ms - GRACE_RENDER_BUDGET_MS
      const deadline = this.grace?.key === key ? Math.min(this.grace.deadline, inferred) : inferred
      this.grace = { key, deadline }
      if (deadline <= this.now()) {
        snapshot = expiredSnapshot
      } else {
        this.graceTimer = setTimeout(() => {
          if (!this.disposed && this.grace?.key === key && this.state.snapshot?.roster) {
            this.publish('ready', expiredSnapshot)
          }
        }, deadline - this.now())
      }
    }
    this.publish('ready', snapshot)
    this.schedule(flight.startedAt + POLL_MS - this.now())
  }
}

export function useRosterController(api: RosterApi, host: ViewerHostContext): RosterControllerState {
  const [state, setState] = useState<RosterControllerState>({ status: 'pending', snapshot: null, revision: 0 })
  const controller = useRef<RosterController | null>(null)

  useLayoutEffect(() => {
    const current = new RosterController(api, setState)
    controller.current = current
    return () => {
      current.dispose()
      controller.current = null
    }
  }, [api])

  useLayoutEffect(() => { controller.current?.updateHost(host) }, [api, host])
  return state
}
