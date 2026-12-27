// @vitest-environment jsdom
import { act, renderHook, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import { subscribeToTwitchAuthorization, type AuthorizationContext } from '../shared/twitchAuthorization'
import { createStatsApi } from './statsApi'
import { useStatsController } from './useStatsController'
import { published, team } from './statsApi.test'

it('ignores late results after switching and clears on access loss', async () => {
  let finish!: (value: typeof team) => void
  const api = { publication: vi.fn(async () => published),
    team: vi.fn().mockReturnValueOnce(new Promise(resolve => { finish = resolve }))
      .mockResolvedValue({ ...team, team_position: 2 }) }
  const host = { visible: true, surface: 'mobile' as const, highlighted: false,
    authorization: { channelId: 'a', role: 'viewer', token: 'token' } }
  const view = renderHook(({ visible }) => useStatsController(api, { ...host, visible }), { initialProps: { visible: true } })
  await waitFor(() => expect(view.result.current.publication?.state).toBe('published'))
  act(() => view.result.current.select(1))
  act(() => view.result.current.select(2))
  await waitFor(() => expect(view.result.current.team?.team_position).toBe(2))
  await act(async () => finish(team))
  expect(view.result.current.team?.team_position).toBe(2)
  view.rerender({ visible: false })
  expect(view.result.current.team).toBeNull()
  view.unmount()
})


it('expires the grant during a poll delay and discards an outstanding team response', async () => {
  vi.useFakeTimers()
  const now = Date.now()
  let authorization: AuthorizationContext | null = null
  const token = 'a.' + btoa(JSON.stringify({ channel_id: 'a', role: 'viewer', exp: (now + 1000) / 1000 })) + '.b'
  subscribeToTwitchAuthorization({ onAuthorized: callback => callback({ channelId: 'a', token }) },
    context => { authorization = context })
  let finish!: (value: typeof team) => void
  const api = { publication: vi.fn(async () => published),
    team: vi.fn().mockResolvedValueOnce(team).mockReturnValueOnce(new Promise(resolve => { finish = resolve })) }
  const host = { visible: true, surface: 'desktop' as const, highlighted: false, authorization }
  const view = renderHook(() => useStatsController(api, host))
  try {
    await act(async () => {})
    await act(async () => view.result.current.select(1))
    expect(view.result.current.team).toBeDefined()
    expect(view.result.current.team).not.toBeNull()
    act(() => view.result.current.select(2))
    await act(async () => vi.advanceTimersByTimeAsync(1000))
    expect(view.result.current.selected).toBeNull()
    expect(view.result.current.publication).toBeNull()
    await act(async () => finish(team))
    expect(view.result.current.team).toBeNull()
    await act(async () => vi.advanceTimersByTimeAsync(3000))
    expect(api.publication).toHaveBeenCalledTimes(1)
  } finally {
    view.unmount()
    vi.useRealTimers()
  }
})


it.each([403, 503])('discards an earlier publication after a team %i', async status => {
  vi.useFakeTimers()
  let finish!: (response: Response) => void
  const pending = new Promise<Response>(resolve => { finish = resolve })
  const read = vi.fn()
    .mockResolvedValueOnce(Response.json(published))
    .mockReturnValueOnce(pending)
    .mockResolvedValueOnce(new Response(null, { status }))
    .mockResolvedValueOnce(Response.json({ state: 'absent' }))
  const api = createStatsApi('https://example.org', read)
  const host = { visible: true, surface: 'desktop' as const, highlighted: false,
    authorization: { channelId: 'a', role: 'viewer', token: 'token' } }
  const view = renderHook(() => useStatsController(api, host))
  try {
    await act(async () => {})
    await act(async () => { await vi.advanceTimersByTimeAsync(3000) })
    await act(async () => view.result.current.select(1))
    expect(view.result.current.publication).toBeNull()
    await act(async () => finish(Response.json(published)))
    expect(view.result.current.publication).toBeNull()
    await act(async () => { await vi.advanceTimersByTimeAsync(3000) })
    expect(view.result.current.publication).toEqual({ state: 'absent' })
  } finally {
    view.unmount()
    vi.useRealTimers()
  }
})

it('honors the shared Retry-After when a team read is rate limited', async () => {
  vi.useFakeTimers()
  const read = vi.fn()
    .mockResolvedValueOnce(Response.json(published))
    .mockResolvedValueOnce(new Response(null, { status: 429, headers: { 'Retry-After': '10' } }))
    .mockResolvedValueOnce(Response.json(published))
    .mockResolvedValueOnce(Response.json(team))
  const api = createStatsApi('https://example.org', read)
  const host = { visible: true, surface: 'mobile' as const, highlighted: false,
    authorization: { channelId: 'a', role: 'viewer', token: 'token' } }
  const view = renderHook(() => useStatsController(api, host))
  try {
    await act(async () => {})
    await act(async () => view.result.current.select(1))
    await act(async () => { await vi.advanceTimersByTimeAsync(9999) })
    expect(read).toHaveBeenCalledTimes(2)
    await act(async () => { await vi.advanceTimersByTimeAsync(1) })
    expect(view.result.current.team).toEqual(team)
  } finally {
    view.unmount()
    vi.useRealTimers()
  }
})


it('reports a stalled publication and recovers on the next poll', async () => {
  vi.useFakeTimers()
  const api = {
    publication: vi.fn().mockImplementationOnce((_auth, signal: AbortSignal) =>
      new Promise((_, reject) => signal.addEventListener('abort', () => reject(new Error('aborted')))))
      .mockResolvedValueOnce(published),
    team: vi.fn(),
  }
  const host = { visible: true, surface: 'mobile' as const, highlighted: false,
    authorization: { channelId: 'a', role: 'viewer', token: 'token' } }
  const view = renderHook(() => useStatsController(api, host))
  try {
    await act(async () => { await vi.advanceTimersByTimeAsync(3000) })
    expect(view.result.current.error).toBe('unavailable')
    await act(async () => { await vi.advanceTimersByTimeAsync(1) })
    expect(view.result.current.error).toBeNull()
    expect(view.result.current.publication).toEqual(published)
  } finally {
    view.unmount()
    vi.useRealTimers()
  }
})


it('clears demo cards on expiry even while publication polling is delayed', async () => {
  vi.useFakeTimers()
  const api = {
    publication: vi.fn().mockResolvedValue({ ...published, demo_expires_at_ms: Date.now() + 1000 }),
    team: vi.fn().mockResolvedValue(team),
  }
  const host = { visible: true, surface: 'mobile' as const, highlighted: false,
    authorization: { channelId: 'a', role: 'viewer', token: 'token' } }
  const view = renderHook(() => useStatsController(api, host))
  try {
    await act(async () => {})
    await act(async () => view.result.current.select(1))
    expect(view.result.current.team).toEqual(team)
    await act(async () => { await vi.advanceTimersByTimeAsync(1000) })
    expect(view.result.current.publication).toBeNull()
    expect(view.result.current.selected).toBeNull()
    expect(view.result.current.team).toBeNull()
  } finally {
    view.unmount()
    vi.useRealTimers()
  }
})
