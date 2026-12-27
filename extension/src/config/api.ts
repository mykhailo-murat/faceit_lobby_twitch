import { validateEbsOrigin } from '../shared/ebsOrigin'
import type { AuthorizationContext } from './twitchAuthorization'

export type Profile = {
  faceit_player_id: string
  faceit_nickname: string
  faceit_profile_url: string
}
export type ChannelLink = Profile & { twitch_channel_id: string }
export type LinkState = { link: ChannelLink | null }
export type Preview = { profile: Profile } & (
  { cs2_eligible: false } |
  { cs2_eligible: true; preview_proof: string; preview_expires_at: string }
)

const statuses = {
  invalid_token: 401, access_denied: 403, invalid_request: 422, invalid_nickname: 400,
  profile_not_found: 404, invalid_preview: 400, preview_expired: 409, cs2_required: 409,
  rate_limit_exceeded: 429, provider_rate_limited: 429, provider_invalid_response: 502,
  player_id_mismatch: 502, provider_unavailable: 503, provider_timeout: 504,
  storage_read_failed: 500, storage_write_failed: 500, stale_unlink: 409,
} as const

type Method = 'GET' | 'POST' | 'PUT' | 'DELETE'

const authenticationErrors = ['invalid_token', 'access_denied']
const providerErrors = ['profile_not_found', 'rate_limit_exceeded', 'provider_rate_limited',
  'provider_invalid_response', 'provider_unavailable', 'provider_timeout']
const operationErrors: Record<Method, readonly string[]> = {
  GET: [...authenticationErrors, 'storage_read_failed'],
  POST: [...authenticationErrors, ...providerErrors, 'invalid_request', 'invalid_nickname'],
  PUT: [...authenticationErrors, ...providerErrors, 'invalid_request', 'invalid_preview',
    'preview_expired', 'cs2_required', 'player_id_mismatch', 'storage_write_failed'],
  DELETE: [...authenticationErrors, 'invalid_request', 'storage_write_failed', 'stale_unlink'],
}

export class ApiError extends Error {
  constructor(
    public readonly code: string,
    message: string,
    public readonly unknown = false,
    public readonly retryAfter?: number,
    public readonly currentLink?: ChannelLink,
  ) { super(message) }
}

export interface ChannelApi {
  demo(context: AuthorizationContext, method: 'GET' | 'PUT' | 'DELETE'): Promise<number | null>
  read(context: AuthorizationContext): Promise<LinkState>
  preview(context: AuthorizationContext, nickname: string): Promise<Preview>
  confirm(context: AuthorizationContext, playerId: string, proof: string): Promise<LinkState>
  unlink(context: AuthorizationContext, playerId: string): Promise<LinkState>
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

const profileKeys = ['faceit_player_id', 'faceit_nickname', 'faceit_profile_url']

function hasProfileFields(value: unknown): value is Profile {
  if (!record(value) || !nonempty(value.faceit_player_id) || !nonempty(value.faceit_nickname) ||
      !nonempty(value.faceit_profile_url)) return false
  const match = /^https:\/\/(?:www\.)?faceit\.com(?:\/[A-Za-z0-9-]+)?\/players\/([A-Za-z0-9._~!$&'()*+,;=:@%-]+)\/?$/
    .exec(value.faceit_profile_url)
  if (!match) return false
  try {
    const playerSegment = decodeURIComponent(match[1])
    return playerSegment !== '.' && playerSegment !== '..' &&
      !Array.from(playerSegment).some(character => {
        const code = character.charCodeAt(0)
        return character === '/' || character === '\\' || /\p{White_Space}/u.test(character) || code < 32 || code === 127
      })
  } catch {
    return false
  }
}

function isProfile(value: unknown): value is Profile {
  return record(value) && exactKeys(value, profileKeys) && hasProfileFields(value)
}

function isLink(value: unknown, channel: string): value is ChannelLink {
  return record(value) && exactKeys(value, [...profileKeys, 'twitch_channel_id']) &&
    value.twitch_channel_id === channel && hasProfileFields(value)
}

function parseState(value: unknown, channel: string, method: string): LinkState | null {
  if (!record(value) || !exactKeys(value, ['link'])) return null
  if (value.link === null && method !== 'PUT') return { link: null }
  if (method !== 'DELETE' && isLink(value.link, channel)) return { link: value.link }
  return null
}

function parsePreview(value: unknown): Preview | null {
  if (!record(value) || !isProfile(value.profile)) return null
  if (value.cs2_eligible === false && exactKeys(value, ['profile', 'cs2_eligible']))
    return { profile: value.profile, cs2_eligible: false }
  if (value.cs2_eligible === true && exactKeys(value, ['profile', 'cs2_eligible', 'preview_proof', 'preview_expires_at']) &&
      nonempty(value.preview_proof) &&
      nonempty(value.preview_expires_at) && Number.isFinite(Date.parse(value.preview_expires_at)))
    return { profile: value.profile, cs2_eligible: true, preview_proof: value.preview_proof,
      preview_expires_at: value.preview_expires_at }
  return null
}

function parseError(value: unknown, response: Response, context: AuthorizationContext, method: Method): ApiError | null {
  if (!record(value) || !exactKeys(value, ['detail']) || !record(value.detail)) return null
  const { code, message, details } = value.detail
  if (!nonempty(code) || !nonempty(message) || !code.startsWith('channel_links.')) return null
  const name = code.slice('channel_links.'.length)
  if (!operationErrors[method].includes(name) || !Object.hasOwn(statuses, name) ||
      statuses[name as keyof typeof statuses] !== response.status) return null
  const retryHeader = response.headers.get('Retry-After')
  const retrySeconds = retryHeader && /^\d+$/.test(retryHeader) ? Number(retryHeader) : undefined
  const retryAfter = retrySeconds !== undefined && Number.isSafeInteger(retrySeconds) &&
    retrySeconds <= Number.MAX_SAFE_INTEGER / 1000 ? retrySeconds : undefined
  if (name === 'stale_unlink') {
    if (!exactKeys(value.detail, ['code', 'message', 'details']) || !record(details) ||
        !exactKeys(details, ['current_link']) || !isLink(details.current_link, context.channelId)) return null
    return new ApiError(code, message, false, undefined, details.current_link)
  }
  if (!exactKeys(value.detail, ['code', 'message'])) return null
  if (name === 'rate_limit_exceeded' && retryAfter === undefined) return null
  return new ApiError(code, message, false, response.status === 429 ? retryAfter : undefined)
}

export function createChannelApi(origin: string, fetcher: typeof fetch = fetch): ChannelApi {
  async function request(context: AuthorizationContext, method: Method, suffix = '', body?: object) {
    const mutation = method === 'PUT' || method === 'DELETE'
    const demo = suffix === '/historical-team-stats/demo'
    const ambiguous = () => new ApiError(
      mutation ? 'unknown_result' : 'request_failed', 'Could not establish the operation result.', mutation,
    )
    let base: URL
    try {
      base = validateEbsOrigin(origin)
    } catch {
      throw new ApiError('request_failed', 'The configuration service address is unavailable.')
    }
    let response: Response
    let value: unknown
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 15_000)
    try {
      response = await fetcher(base.origin + '/api/v1/channels/' + encodeURIComponent(context.channelId) +
        (demo ? suffix : '/faceit-link' + suffix), {
        method, headers: { Authorization: 'Bearer ' + context.token,
          ...(body ? { 'Content-Type': 'application/json' } : {}) },
        ...(body ? { body: JSON.stringify(body) } : {}), cache: 'no-store', redirect: 'error', signal: controller.signal,
      })
      value = await response.json()
    } catch {
      throw ambiguous()
    } finally {
      clearTimeout(timer)
    }
    if (response.status !== 200) {
      throw parseError(value, response, context, method) ?? ambiguous()
    }
    if (demo) {
      if (!record(value) || !exactKeys(value, ['expires_at_ms'])) throw ambiguous()
      const expires = value.expires_at_ms
      if (expires === null && method !== 'PUT') return null
      if (method !== 'DELETE' && typeof expires === 'number' && Number.isSafeInteger(expires) && expires > 0)
        return expires
      throw ambiguous()
    }
    const parsed = method === 'POST' ? parsePreview(value) : parseState(value, context.channelId, method)
    if (!parsed) throw ambiguous()
    return parsed
  }

  return {
    demo: (context, method) => request(context, method, '/historical-team-stats/demo') as Promise<number | null>,
    read: (context) => request(context, 'GET') as Promise<LinkState>,
    preview: (context, nickname) => request(context, 'POST', '/preview', { nickname }) as Promise<Preview>,
    confirm: async (context, playerId, proof) => {
      const result = await request(context, 'PUT', '', {
        faceit_player_id: playerId, preview_proof: proof,
      }) as LinkState
      if (result.link?.faceit_player_id !== playerId)
        throw new ApiError('unknown_result', 'Could not establish the operation result.', true)
      return result
    },
    unlink: (context, playerId) => request(context, 'DELETE',
      '?expected_player_id=' + encodeURIComponent(playerId)) as Promise<LinkState>,
  }
}
