// @vitest-environment jsdom
import { act, renderHook } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import * as Api from './api'
import * as Controller from './useRosterController'

const host = {
  surface: 'desktop' as const, visible: true, highlighted: false,
  authorization: { channelId: 'a', role: 'viewer', token: 'current' },
}
function available(match = 'm'): Api.RosterSnapshot {
  return { state: 'available', grace_remaining_ms: null, roster: {
    faceit_match_id: match, linked_faceit_player_id: 'p1-0',
    teams: ([1, 2] as const).map(team => ({
      team_position: team, team_name: null, players: Array.from({ length: 5 }, (_, i) => ({
        faceit_player_id: 'p' + team + '-' + i, nickname: 'Nick ' + i,
      })),
    })),
  } }
}

function grace(remaining: number, startedAt = 100): Api.RosterSnapshot {
  return { ...available(), state: 'temporarily_unavailable', grace_remaining_ms: remaining, grace_started_at_ms: startedAt } as Api.RosterSnapshot
}

function setup(api: Api.RosterApi) {
  expect(Controller, 'Roster controller missing').toBeDefined()
  const updates: Controller.RosterControllerState[] = []
  const controller = new Controller.RosterController(api, state => updates.push(state), () => Date.now())
  return { controller, state: () => updates.at(-1)! }
}

afterEach(() => vi.useRealTimers())

test('hung poll hits independent deadline and late reply is discarded', async () => {
  vi.useFakeTimers()
  let resolveLate: ((snapshot: Api.RosterSnapshot) => void) | undefined
  const read = vi.fn<Api.RosterApi['read']>().mockResolvedValueOnce(available())
    .mockImplementationOnce(() => new Promise(resolve => { resolveLate = resolve }))
    .mockImplementation(() => new Promise(() => {}))
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  expect(state().snapshot?.roster?.faceit_match_id).toBe('m')
  await vi.advanceTimersByTimeAsync(3000)
  expect(read).toHaveBeenCalledTimes(2)
  await vi.advanceTimersByTimeAsync(2999)
  expect(state().snapshot?.roster).not.toBeNull()
  await vi.advanceTimersByTimeAsync(1)
  expect(state().snapshot).toBeNull()
  expect(state().status).toBe('read_error')
  expect(read.mock.calls[1][1].aborted).toBe(true)
  resolveLate?.(available('obsolete'))
  await vi.advanceTimersByTimeAsync(0)
  expect(state().snapshot).toBeNull()
  controller.dispose()
})

test('host visibility and changed token fence generations and reset selection', async () => {
  vi.useFakeTimers()
  const read = vi.fn<Api.RosterApi['read']>().mockResolvedValue(available())
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  const revision = state().revision
  controller.updateHost({ ...host, highlighted: true })
  expect(read).toHaveBeenCalledTimes(1)
  controller.updateHost({ ...host, visible: false })
  expect(state().snapshot).toBeNull()
  await vi.advanceTimersByTimeAsync(10_000)
  expect(read).toHaveBeenCalledTimes(1)
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  expect(read).toHaveBeenCalledTimes(2)
  expect(state().revision).toBeGreaterThan(revision)
  controller.updateHost({ ...host, authorization: { ...host.authorization, token: 'new' } })
  await vi.advanceTimersByTimeAsync(0)
  expect(read.mock.calls.at(-1)?.[0].token).toBe('new')
  controller.dispose()
})

test('grace deadline reserves render time, cannot extend, and clears on the earlier timer', async () => {
  vi.useFakeTimers()
  const read = vi.fn<Api.RosterApi['read']>().mockResolvedValueOnce(grace(5000))
    .mockResolvedValue(grace(60000))
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  const revision = state().revision
  await vi.advanceTimersByTimeAsync(3000)
  expect(state().revision).toBe(revision)
  await vi.advanceTimersByTimeAsync(1499)
  expect(state().snapshot?.roster).not.toBeNull()
  await vi.advanceTimersByTimeAsync(1)
  expect(state().snapshot).toEqual({ state: 'temporarily_unavailable', roster: null, grace_remaining_ms: null })
  expect(state().revision).toBeGreaterThan(revision)
  await vi.advanceTimersByTimeAsync(3000)
  expect(state().snapshot?.roster).toBeNull()
  controller.dispose()
})

test('valid recovery preserves selection and rate limit defers the next request', async () => {
  vi.useFakeTimers()
  const read = vi.fn<Api.RosterApi['read']>().mockResolvedValueOnce(grace(6000))
    .mockResolvedValueOnce(available()).mockRejectedValueOnce(new Api.RosterApiError('roster_rate_limited', 10000))
    .mockResolvedValue(available('next'))
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  const revision = state().revision
  await vi.advanceTimersByTimeAsync(3000)
  expect(state().revision).toBe(revision)
  expect(state().snapshot?.state).toBe('available')
  await vi.advanceTimersByTimeAsync(3000)
  expect(state().status).toBe('rate_limited')
  expect(state().snapshot).toBeNull()
  await vi.advanceTimersByTimeAsync(9999)
  expect(read).toHaveBeenCalledTimes(3)
  await vi.advanceTimersByTimeAsync(1)
  expect(state().snapshot?.roster?.faceit_match_id).toBe('next')
  controller.dispose()
})



test('the React hook discards old channel responses and stops on unmount', async () => {
  vi.useFakeTimers()
  let oldResolve: ((value: Api.RosterSnapshot) => void) | undefined
  const read = vi.fn<Api.RosterApi['read']>()
    .mockImplementationOnce(() => new Promise(resolve => { oldResolve = resolve }))
    .mockResolvedValue(available('new-channel'))
  const api = { read }
  const hook = renderHook(({ context }) => Controller.useRosterController(api, context), {
    initialProps: { context: host },
  })
  hook.rerender({ context: { ...host, authorization: { ...host.authorization, channelId: 'b', token: 'changed' } } })
  await act(async () => { await vi.advanceTimersByTimeAsync(0) })
  expect(hook.result.current.snapshot?.roster?.faceit_match_id).toBe('new-channel')
  await act(async () => { oldResolve?.(available('old-channel')); await vi.advanceTimersByTimeAsync(0) })
  expect(hook.result.current.snapshot?.roster?.faceit_match_id).toBe('new-channel')
  hook.unmount()
  await vi.advanceTimersByTimeAsync(10_000)
  expect(read).toHaveBeenCalledTimes(2)
})



test('a rejected current authorization waits for a fresh token or host reopen', async () => {
  vi.useFakeTimers()
  const read = vi.fn<Api.RosterApi['read']>().mockRejectedValueOnce(new Api.RosterApiError('invalid_token'))
    .mockResolvedValue(available())
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  expect(state().status).toBe('invalid_authorization')
  await vi.advanceTimersByTimeAsync(9000)
  expect(read).toHaveBeenCalledTimes(1)
  controller.updateHost({ ...host, authorization: { ...host.authorization, token: 'renewed' } })
  await vi.advanceTimersByTimeAsync(0)
  expect(state().snapshot?.roster).not.toBeNull()
  controller.dispose()
})


test('reopening the same match during a distinct outage uses its new grace interval', async () => {
  vi.useFakeTimers()
  const read = vi.fn<Api.RosterApi['read']>().mockResolvedValueOnce(grace(1000, 100))
    .mockResolvedValue(grace(60_000, 200))
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  controller.updateHost({ ...host, visible: false })
  await vi.advanceTimersByTimeAsync(10_000)
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  expect(state().snapshot?.roster?.faceit_match_id).toBe('m')
  expect(state().snapshot?.grace_remaining_ms).toBe(60_000)
  controller.dispose()
})

test('a failed read cannot extend the same interruption but a new interruption restores it', async () => {
  vi.useFakeTimers()
  const read = vi.fn<Api.RosterApi['read']>().mockResolvedValueOnce(grace(5000, 100))
    .mockRejectedValueOnce(new Api.RosterApiError('read_failed'))
    .mockResolvedValueOnce(grace(60_000, 100))
    .mockResolvedValue(grace(60_000, 200))
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  await vi.advanceTimersByTimeAsync(3000)
  expect(state().status).toBe('read_error')
  await vi.advanceTimersByTimeAsync(3000)
  expect(state().snapshot?.roster).toBeNull()
  await vi.advanceTimersByTimeAsync(3000)
  expect(state().snapshot?.roster?.faceit_match_id).toBe('m')
  controller.dispose()
})


test('grace shorter than the render budget hides without scheduling a late roster', async () => {
  vi.useFakeTimers()
  const read = vi.fn<Api.RosterApi['read']>().mockResolvedValue(grace(500))
  const { controller, state } = setup({ read })
  controller.updateHost(host)
  await vi.advanceTimersByTimeAsync(0)
  expect(state().snapshot?.roster).toBeNull()
  expect(state().snapshot?.state).toBe('temporarily_unavailable')
  controller.dispose()
})
