// @vitest-environment jsdom
import { act, renderHook, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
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
