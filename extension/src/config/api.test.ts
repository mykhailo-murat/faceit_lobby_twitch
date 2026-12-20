import { expect, test, vi } from 'vitest'
import { createChannelApi, ApiError } from './api'

const context = { channelId: 'channel /a', role: 'broadcaster', token: 'fixture-token' }
const profile = {
  faceit_player_id: 'player /a', faceit_nickname: 'Example',
  faceit_profile_url: 'https://www.faceit.com/en/players/Example',
}
const link = { ...profile, twitch_channel_id: context.channelId }

test('uses four typed request shapes with current authorization', async () => {
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ link: null }))
    .mockResolvedValueOnce(Response.json({ profile, cs2_eligible: true, preview_proof: 'fixture-proof',
      preview_expires_at: '2030-01-01T00:00:00Z' }))
    .mockResolvedValueOnce(Response.json({ link }))
    .mockResolvedValueOnce(Response.json({ link: null }))
  const api = createChannelApi('https://ebs.example.test', fetcher)
  expect(await api.read(context)).toEqual({ link: null })
  const preview = await api.preview(context, 'Example')
  expect(preview.cs2_eligible).toBe(true)
  await api.confirm(context, profile.faceit_player_id, 'fixture-proof')
  await api.unlink(context, profile.faceit_player_id)
  const calls = fetcher.mock.calls
  expect(calls.map(([, options]) => options?.method)).toEqual(['GET', 'POST', 'PUT', 'DELETE'])
  expect(calls[0][0]).toContain('/channels/channel%20%2Fa/faceit-link')
  expect(calls[1][1]?.body).toBe(JSON.stringify({ nickname: 'Example' }))
  expect(calls[2][1]?.body).toBe(JSON.stringify({ faceit_player_id: 'player /a', preview_proof: 'fixture-proof' }))
  expect(calls[3][0]).toContain('expected_player_id=player%20%2Fa')
  expect(new Headers(calls[3][1]?.headers).get('Authorization')).toBe('Bearer fixture-token')
})

test('distinguishes confirmed errors, stale link and unknown mutations', async () => {
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ detail: { code: 'channel_links.rate_limit_exceeded', message: 'Wait' } },
      { status: 429, headers: { 'Retry-After': '15' } }))
    .mockResolvedValueOnce(Response.json({ detail: { code: 'channel_links.stale_unlink', message: 'Changed',
      details: { current_link: link } } }, { status: 409 }))
    .mockRejectedValueOnce(new TypeError('network'))
    .mockResolvedValueOnce(Response.json({ link: null }))
  const api = createChannelApi('https://ebs.example.test', fetcher)
  await expect(api.preview(context, 'Example')).rejects.toMatchObject({ code: 'channel_links.rate_limit_exceeded', retryAfter: 15 })
  await expect(api.unlink(context, 'old')).rejects.toMatchObject({ code: 'channel_links.stale_unlink', currentLink: link })
  await expect(api.confirm(context, 'p', 'proof')).rejects.toMatchObject({ unknown: true })
  await expect(api.confirm(context, 'p', 'proof')).rejects.toBeInstanceOf(ApiError)
  expect(fetcher).toHaveBeenCalledTimes(4)
})


test('unexpected contract errors and mismatched committed identity are ambiguous mutations', async () => {
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ detail: {
      code: 'channel_links.storage_read_failed', message: 'Unexpected read failure',
    } }, { status: 500 }))
    .mockResolvedValueOnce(Response.json({ detail: {
      code: 'channel_links.provider_rate_limited', message: 'Unexpected unlink failure',
    } }, { status: 429 }))
    .mockResolvedValueOnce(Response.json({ link }))
  const api = createChannelApi('https://ebs.example.test', fetcher)
  await expect(api.confirm(context, 'p', 'proof')).rejects.toMatchObject({ unknown: true })
  await expect(api.unlink(context, 'p')).rejects.toMatchObject({ unknown: true })
  await expect(api.confirm(context, 'different', 'proof')).rejects.toMatchObject({ unknown: true })
})


test('contradictory and non-contract mutation envelopes require reconciliation', async () => {
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ link: null, detail: {
      code: 'channel_links.storage_write_failed', message: 'Failed',
    } }))
    .mockResolvedValueOnce(Response.json({ link, detail: {
      code: 'channel_links.storage_write_failed', message: 'Failed',
    } }, { status: 500 }))
    .mockResolvedValueOnce(Response.json({ detail: {
      code: 'channel_links.invalid_request', message: 'Failed', details: { current_link: link },
    } }, { status: 422 }))
    .mockResolvedValueOnce(Response.json({ link: { ...link, unexpected: true } }))
  const api = createChannelApi('https://ebs.example.test', fetcher)
  await expect(api.unlink(context, 'p')).rejects.toMatchObject({ unknown: true })
  await expect(api.confirm(context, 'p', 'proof')).rejects.toMatchObject({ unknown: true })
  await expect(api.unlink(context, 'p')).rejects.toMatchObject({ unknown: true })
  await expect(api.confirm(context, link.faceit_player_id, 'proof')).rejects.toMatchObject({ unknown: true })
})


test.each(['Nick%ZZ', '{}', 'Nick/../../', '%2e%2e', '%2fother', '%C2%85', 'Nick\\other'])(
  'an unusable profile URL in a mutation result requires reconciliation (%s)', async invalidPath => {
    const bad = { ...link, faceit_profile_url: 'https://www.faceit.com/en/players/' + invalidPath }
    const fetcher = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ link: bad }))
    const api = createChannelApi('https://ebs.example.test', fetcher)
    await expect(api.confirm(context, link.faceit_player_id, 'proof')).rejects.toMatchObject({ unknown: true })
  })


test('encoded non-whitespace Unicode segment is accepted by the client', async () => {
  const valid = { ...link, faceit_profile_url: 'https://www.faceit.com/en/players/%EF%BB%BF' }
  const fetcher = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ link: valid }))
  const api = createChannelApi('https://ebs.example.test', fetcher)
  expect(await api.confirm(context, link.faceit_player_id, 'proof')).toEqual({ link: valid })
})
