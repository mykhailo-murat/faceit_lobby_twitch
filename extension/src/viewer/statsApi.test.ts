import { expect, it } from 'vitest'
import { createStatsApi, decodePublication, decodeTeam } from './statsApi'

export const published = {
  state: 'published' as const, generation: 1, faceit_match_id: 'match', link_token: 'link',
  teams: [{ team_position: 1 as const, team_name: 'Alpha' }, { team_position: 2 as const, team_name: 'Bravo' }],
}
const sample = { value: 0, count: 1 }
export const card = {
  nickname: 'Player', faceit_player_id: 'p', country: 'ua', avatar_url: null, elo: 1500, skill_level: 7,
  recent: ['W', null, 'L'] as const, lifetime: { cs2: 100, csgo: null },
  maps: [{ map_id: 'de_dust2', short_name: 'DUS', matches: 0, rating: { count: 0, value: null } }],
  metrics: { wins: sample, rating: sample, swing: sample, kills: sample, deaths: sample, assists: sample,
    kd: sample, kr: sample, adr: sample },
}
export const team = {
  generation: 1, faceit_match_id: 'match', link_token: 'link', gameplay_started_at: 100,
  team_position: 1 as const, linked_faceit_player_id: 'p0',
  players: Array.from({ length: 5 }, (_, i) => ({ ...card, faceit_player_id: 'p' + i })),
}

it('checks the selected team, membership and samples', () => {
  expect(decodePublication(published)).toEqual(published)
  expect(decodeTeam(team, published, 1)).toEqual(team)
  expect(decodeTeam(team, published, 2)).toBeNull()
  expect(decodeTeam({ ...team, generation: 2 }, published, 1)).toBeNull()
  expect(decodeTeam({ ...team, players: Array(5).fill(card) }, published, 1)).toBeNull()
  expect(decodeTeam({ ...team, players: [{ ...team.players[0], metrics: {
    ...card.metrics, wins: { count: 31, value: 90 },
  } }, ...team.players.slice(1)] }, published, 1)).toBeNull()
})


it.each([[401, 'invalid_token'], [403, 'access_denied'], [503, 'authorization_unavailable']])(
  'handles empty access response %i before decoding the body', async (status, code) => {
    const api = createStatsApi('https://example.org', async () => new Response(null, { status }))
    const auth = { channelId: 'a', token: 'fixture', role: 'viewer' }
    await expect(api.publication(auth, new AbortController().signal)).rejects.toMatchObject({ code })
  },
)
