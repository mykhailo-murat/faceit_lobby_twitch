import { validateEbsOrigin } from '../shared/ebsOrigin'
import type { AuthorizationContext } from '../shared/twitchAuthorization'

export type RosterPlayer = { faceit_player_id: string; nickname: string }
export type RosterTeam = { team_position: 1 | 2; team_name: string | null; players: RosterPlayer[] }
export type MatchRoster = { faceit_match_id: string; linked_faceit_player_id: string; teams: RosterTeam[] }
export type HiddenRosterState = 'unconfigured' | 'no_match' | 'preparing' | 'invalid_roster' | 'temporarily_unavailable'
export type RosterSnapshot =
  | { state: 'available'; roster: MatchRoster; grace_remaining_ms: null }
  | { state: 'temporarily_unavailable'; roster: MatchRoster; grace_remaining_ms: number; grace_started_at_ms: number }
  | { state: HiddenRosterState; roster: null; grace_remaining_ms: null }

const statuses = {
  invalid_token: 401, access_denied: 403, roster_rate_limited: 429,
  storage_read_failed: 500, authorization_unavailable: 503,
} as const

export type RosterErrorCode = keyof typeof statuses | 'read_failed'

export class RosterApiError extends Error {
  constructor(public readonly code: RosterErrorCode, public readonly retryAfterMs?: number) {
    super(code)
  }
}

export interface RosterApi {
  read(context: AuthorizationContext, signal: AbortSignal): Promise<RosterSnapshot>
}

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function nonempty(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0
}

function exactKeys(value: Record<string, unknown>, keys: readonly string[]): boolean {
  return Object.keys(value).length === keys.length && keys.every(key => Object.hasOwn(value, key))
}

function isRoster(value: unknown): value is MatchRoster {
  if (!record(value) || !exactKeys(value, ['faceit_match_id', 'linked_faceit_player_id', 'teams']) ||
      !nonempty(value.faceit_match_id) || value.faceit_match_id.length > 256 ||
      !nonempty(value.linked_faceit_player_id) || !Array.isArray(value.teams) ||
      value.teams.length !== 2) return false
  const ids = new Set<string>()
  for (const [index, team] of value.teams.entries()) {
    if (!record(team) || !exactKeys(team, ['team_position', 'team_name', 'players']) ||
        team.team_position !== index + 1 || (team.team_name !== null && !nonempty(team.team_name)) ||
        !Array.isArray(team.players) || team.players.length !== 5) return false
    for (const player of team.players) {
      if (!record(player) || !exactKeys(player, ['faceit_player_id', 'nickname']) ||
          !nonempty(player.faceit_player_id) || !nonempty(player.nickname) ||
          ids.has(player.faceit_player_id)) return false
      ids.add(player.faceit_player_id)
    }
  }
  return ids.size === 10 && ids.has(value.linked_faceit_player_id)
}

const hiddenStates: readonly HiddenRosterState[] = [
  'unconfigured', 'no_match', 'preparing', 'invalid_roster', 'temporarily_unavailable',
]

export function decodeSnapshot(value: unknown): RosterSnapshot | null {
  if (!record(value)) return null
  const baseKeys = ['state', 'roster', 'grace_remaining_ms']
  if (exactKeys(value, baseKeys) && value.roster === null && value.grace_remaining_ms === null &&
      typeof value.state === 'string' && hiddenStates.includes(value.state as HiddenRosterState)) {
    return { state: value.state as HiddenRosterState, roster: null, grace_remaining_ms: null }
  }
  if (!isRoster(value.roster)) return null
  if (exactKeys(value, baseKeys) && value.state === 'available' && value.grace_remaining_ms === null) {
    return { state: 'available', roster: value.roster, grace_remaining_ms: null }
  }
  if (exactKeys(value, [...baseKeys, 'grace_started_at_ms']) && value.state === 'temporarily_unavailable' &&
      typeof value.grace_remaining_ms === 'number' && Number.isInteger(value.grace_remaining_ms) &&
      value.grace_remaining_ms >= 1 && value.grace_remaining_ms <= 60_000 &&
      typeof value.grace_started_at_ms === 'number' && Number.isSafeInteger(value.grace_started_at_ms) &&
      value.grace_started_at_ms >= 0) {
    return { state: 'temporarily_unavailable', roster: value.roster, grace_remaining_ms: value.grace_remaining_ms,
      grace_started_at_ms: value.grace_started_at_ms }
  }
  return null
}

function decodeError(value: unknown, response: Response): RosterApiError | null {
  if (!record(value) || !exactKeys(value, ['detail']) || !record(value.detail) ||
      !exactKeys(value.detail, ['code', 'message']) || !nonempty(value.detail.code) ||
      !nonempty(value.detail.message) || !value.detail.code.startsWith('matches.')) return null
  const code = value.detail.code.slice('matches.'.length) as keyof typeof statuses
  if (!Object.hasOwn(statuses, code) || statuses[code] !== response.status) return null
  if (code === 'roster_rate_limited') {
    const header = response.headers.get('Retry-After')
    const seconds = header && /^\d+$/.test(header) ? Number(header) : NaN
    if (!Number.isSafeInteger(seconds) || seconds > Math.floor(2_147_483_647 / 1000)) return null
    return new RosterApiError(code, seconds * 1000)
  }
  return new RosterApiError(code)
}

export function createRosterApi(origin: string, fetcher: typeof fetch = fetch): RosterApi {
  return {
    async read(context, signal) {
      let response: Response
      let value: unknown
      try {
        const base = validateEbsOrigin(origin)
        if (!nonempty(context.channelId) || ['.', '..'].includes(context.channelId) ||
            !nonempty(context.token) || !['viewer', 'moderator', 'broadcaster'].includes(context.role)) {
          throw new Error('Invalid viewer context')
        }
        response = await fetcher(base.origin + '/api/v1/channels/' + encodeURIComponent(context.channelId) + '/match-roster', {
          method: 'GET', headers: { Authorization: 'Bearer ' + context.token },
          cache: 'no-store', redirect: 'error', signal,
        })
        if (response.redirected) throw new Error('Redirect rejected')
        value = await response.json()
      } catch {
        throw new RosterApiError('read_failed')
      }
      if (response.status !== 200) throw decodeError(value, response) ?? new RosterApiError('read_failed')
      const snapshot = decodeSnapshot(value)
      if (!snapshot) throw new RosterApiError('read_failed')
      return snapshot
    },
  }
}
