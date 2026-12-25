import { expect, test, vi } from 'vitest'
import * as Api from './api'

const context = { channelId: 'channel/with spaces', role: 'viewer', token: 'current-token' }
const roster = {
  faceit_match_id: 'match-a', linked_faceit_player_id: 'p1-0',
  teams: [1, 2].map(team => ({ team_position: team, team_name: team === 1 ? 'First' : null,
    players: Array.from({ length: 5 }, (_, i) => ({ faceit_player_id: 'p' + team + '-' + i, nickname: 'Nick ' + i })) })),
}
const available = { state: 'available', roster, grace_remaining_ms: null }
const grace = { state: 'temporarily_unavailable', roster, grace_remaining_ms: 60_000, grace_started_at_ms: 123 }

test('reads authenticated channel with safe origin and caller signal', async () => {
  expect(Api, 'Roster HTTP client missing').toBeDefined()
  const fetcher = vi.fn<typeof fetch>().mockResolvedValue(Response.json(available))
  const signal = new AbortController().signal
  const api = Api.createRosterApi('https://ebs.example.test', fetcher)
  expect(await api.read(context, signal)).toEqual(available)
  expect(fetcher).toHaveBeenCalledWith('https://ebs.example.test/api/v1/channels/channel%2Fwith%20spaces/match-roster', {
    method: 'GET', headers: { Authorization: 'Bearer current-token' },
    cache: 'no-store', redirect: 'error', signal,
  })
  await expect(Api.createRosterApi('http://remote.example.test', fetcher).read(context, signal)).rejects.toMatchObject({ code: 'read_failed' })
  expect(fetcher).toHaveBeenCalledTimes(1)
})

test('decodes only complete exact snapshot variants', () => {
  expect(Api.decodeSnapshot(available)).toEqual(available)
  expect(Api.decodeSnapshot(grace)).toEqual(grace)
  for (const state of ['unconfigured', 'no_match', 'preparing', 'invalid_roster', 'temporarily_unavailable']) {
    const hidden = { state, roster: null, grace_remaining_ms: null }
    expect(Api.decodeSnapshot(hidden)).toEqual(hidden)
  }
  for (const invalid of [
    { ...available, grace_remaining_ms: 1 },
    { ...grace, grace_remaining_ms: 0 }, { ...grace, grace_remaining_ms: 60001 },
    { ...grace, grace_remaining_ms: '15' }, { ...grace, grace_started_at_ms: null },
    { ...grace, grace_started_at_ms: 1.5 }, { ...grace, grace_started_at_ms: undefined }, { ...available, extra: true },
    { ...available, roster: null },
    { ...available, roster: { ...roster, linked_faceit_player_id: 'foreign' } },
    { ...available, roster: { ...roster, teams: [...roster.teams].reverse() } },
    { ...available, roster: { ...roster, teams: [roster.teams[0], roster.teams[0]] } },
    { ...available, roster: { ...roster, teams: [roster.teams[0], { ...roster.teams[1], players: roster.teams[1].players.slice(1) }] } },
  ]) expect(Api.decodeSnapshot(invalid)).toBeNull()
})

test('validates known status error envelope and Retry-After', async () => {
  const fetcher = vi.fn<typeof fetch>().mockResolvedValueOnce(Response.json(
    { detail: { code: 'matches.roster_rate_limited', message: 'opaque server text' } },
    { status: 429, headers: { 'Retry-After': '12' } },
  )).mockResolvedValueOnce(Response.json(
    { detail: { code: 'matches.invalid_token', message: 'opaque server text' } },
    { status: 500 },
  ))
  const api = Api.createRosterApi('http://localhost:8000', fetcher)
  const signal = new AbortController().signal
  await expect(api.read(context, signal)).rejects.toMatchObject({ code: 'roster_rate_limited', retryAfterMs: 12000 })
  await expect(api.read(context, signal)).rejects.toMatchObject({ code: 'read_failed' })
})
