import { validateEbsOrigin } from '../shared/ebsOrigin'
import type { AuthorizationContext } from '../shared/twitchAuthorization'
import { RosterApiError } from './api'

export type Position = 1 | 2
type Context = { faceit_match_id: string; link_token: string; generation: number }
export type Published = Context & { state: 'published'; demo_expires_at_ms?: number; teams: { team_position: Position; team_name: string | null }[] }
export type Publication = Published | { state: 'absent' } | (Context & { state: 'loading' })
export type Metric = { value: number | null; count: number | null }
export type PlayerCard = {
  faceit_player_id: string; nickname: string; avatar_url: string | null; country: string | null
  elo: number | null; skill_level: number | null; recent: ('W' | 'L' | 'D' | null)[]
  lifetime: { cs2: number | null; csgo: number | null }
  metrics: Record<'wins' | 'rating' | 'swing' | 'kills' | 'deaths' | 'assists' | 'kd' | 'kr' | 'adr', Metric>
  maps: { map_id: string; short_name: string; matches: number | null; rating: Metric }[]
}
export type SelectedTeam = Context & {
  team_position: Position; gameplay_started_at: number; linked_faceit_player_id: string | null; players: PlayerCard[]
}

const contextKeys = ['faceit_match_id', 'generation', 'link_token']
const fields = ['wins', 'rating', 'swing', 'kills', 'deaths', 'assists', 'kd', 'kr', 'adr']
function exact(x: unknown, keys: string[]): x is Record<string, unknown> {
  return typeof x === 'object' && x !== null && !Array.isArray(x) &&
    Object.keys(x).length === keys.length && keys.every(k => Object.hasOwn(x, k))
}
function text(x: unknown): x is string {
  return typeof x === 'string' && x.trim().length > 0
}
function count(x: unknown): x is number {
  return typeof x === 'number' && Number.isSafeInteger(x) && x >= 0
}
function context(x: Record<string, unknown>) {
  return text(x.faceit_match_id) && x.faceit_match_id.length <= 256 && text(x.link_token) && count(x.generation)
}
export function decodePublication(x: unknown): Publication | null {
  if (exact(x, ['state']) && x.state === 'absent') return { state: 'absent' }
  if (exact(x, [...contextKeys, 'state']) && x.state === 'loading' && context(x)) return x as Publication
  const demo = typeof x === 'object' && x !== null && Object.hasOwn(x, 'demo_expires_at_ms')
  if (!exact(x, [...contextKeys, 'state', 'teams', ...(demo ? ['demo_expires_at_ms'] : [])]) ||
    (demo && (!count(x.demo_expires_at_ms) || x.demo_expires_at_ms === 0)) ||
    !context(x) || x.state !== 'published' ||
    !Array.isArray(x.teams) || x.teams.length !== 2 || !x.teams.every((t, i) =>
      exact(t, ['team_position', 'team_name']) && t.team_position === i + 1 &&
      (t.team_name === null || text(t.team_name)))) return null
  return x as Published
}
function metric(x: unknown, maximum: number): x is Metric {
  if (!exact(x, ['count', 'value'])) return false
  if (x.count === null || x.count === 0) return x.value === null
  return count(x.count) && x.count <= maximum && Number.isFinite(x.value)
}
function player(x: unknown): x is PlayerCard {
  if (!exact(x, ['nickname', 'faceit_player_id', 'avatar_url', 'country', 'elo', 'skill_level',
    'recent', 'lifetime', 'metrics', 'maps']) || !text(x.nickname) || !text(x.faceit_player_id) ||
    ![x.avatar_url, x.country].every(z => z === null || text(z)) ||
    ![x.elo, x.skill_level].every(z => z === null || count(z)) ||
    !exact(x.lifetime, ['cs2', 'csgo']) || !Object.values(x.lifetime).every(z => z === null || count(z)) ||
    !Array.isArray(x.recent) || x.recent.length > 5 || !x.recent.every(z => ['W', 'L', 'D', null].includes(z)) ||
    !exact(x.metrics, fields) || !Object.values(x.metrics).every(z => metric(z, 30)) ||
    !Array.isArray(x.maps) || !x.maps.length) return false
  const wins = x.metrics.wins as Metric
  if (wins.value !== null && (wins.value < 0 || wins.value > 100)) return false
  return x.maps.every(m => exact(m, ['map_id', 'short_name', 'matches', 'rating']) &&
    text(m.map_id) && text(m.short_name) && (m.matches === null || count(m.matches)) &&
    metric(m.rating, m.matches ?? Number.MAX_SAFE_INTEGER))
}
export function decodeTeam(x: unknown, pub: Published, position: Position): SelectedTeam | null {
  if (!exact(x, [...contextKeys, 'team_position', 'gameplay_started_at', 'linked_faceit_player_id', 'players']) ||
      !context(x) || x.faceit_match_id !== pub.faceit_match_id || x.link_token !== pub.link_token ||
      x.generation !== pub.generation || x.team_position !== position || !count(x.gameplay_started_at) ||
      !x.gameplay_started_at || !Array.isArray(x.players) || x.players.length !== 5 ||
      !x.players.every(player)) return null
  const ids = new Set(x.players.map(p => p.faceit_player_id))
  if (ids.size !== 5 || (x.linked_faceit_player_id !== null && (!text(x.linked_faceit_player_id) || !ids.has(x.linked_faceit_player_id)))) return null
  const pool = x.players[0].maps.map(m => m.map_id)
  if (new Set(pool).size !== pool.length || !x.players.every(p =>
    p.maps.length === pool.length && p.maps.every((m, i) => m.map_id === pool[i]))) return null
  return x as SelectedTeam
}

export function createStatsApi(origin: string, fetcher: typeof fetch = fetch) {
  async function read(auth: AuthorizationContext, signal: AbortSignal, suffix = '') {
    const base = validateEbsOrigin(origin)
    if (!text(auth.channelId) || ['.', '..'].includes(auth.channelId) || !text(auth.token) ||
      !['viewer', 'moderator', 'broadcaster'].includes(auth.role)) throw new RosterApiError('invalid_token')
    const response = await fetcher(base.origin + '/api/v1/channels/' + encodeURIComponent(auth.channelId) +
      '/historical-team-stats' + suffix, { headers: { Authorization: 'Bearer ' + auth.token },
        cache: 'no-store', redirect: 'error', signal })
    if (response.redirected) throw new RosterApiError('read_failed')
    if (response.status === 200) return response.json()
    if (response.status === 401) throw new RosterApiError('invalid_token')
    if (response.status === 403) throw new RosterApiError('access_denied')
    if (response.status === 503) throw new RosterApiError('authorization_unavailable')
    if (response.status === 429) {
      const seconds = Number(response.headers.get('Retry-After'))
      throw new RosterApiError('roster_rate_limited', count(seconds) && seconds > 0 ? seconds * 1000 : 3000)
    }
    throw new RosterApiError('storage_read_failed')
  }
  return {
    async publication(auth: AuthorizationContext, signal: AbortSignal) {
      const result = decodePublication(await read(auth, signal))
      if (!result) throw new RosterApiError('read_failed')
      return result
    },
    async team(auth: AuthorizationContext, pub: Published, position: Position, signal: AbortSignal) {
      const query = new URLSearchParams({ generation: String(pub.generation), link_token: pub.link_token,
        faceit_match_id: pub.faceit_match_id })
      const result = decodeTeam(await read(auth, signal, '/teams/' + position + '?' + query), pub, position)
      if (!result) throw new RosterApiError('read_failed')
      return result
    },
  }
}
export type StatsApi = ReturnType<typeof createStatsApi>
