// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { DesktopRosterOverlay } from './DesktopRosterOverlay'
import { MobileRosterView } from './MobileRosterView'
import { published, team } from './statsApi.test'
import { useStatsController, type StatsView } from './useStatsController'
afterEach(cleanup)
import { createStatsApi, type Publication } from './statsApi'

const auth = { channelId: 'a', token: 'fixture', role: 'viewer' }
const view: StatsView = { publication: published, selected: 1,
  team: { ...team, players: team.players.map(p => ({ ...p, recent: [...p.recent] })) },
  error: null, revision: 1, select: vi.fn() }
const state = { snapshot: null, revision: 0, status: 'ready' as const }

it('desktop displays one team and clears on access loss', () => {
  const host = { authorization: auth, visible: true, highlighted: true, surface: 'desktop' as const }
  const page = render(<DesktopRosterOverlay host={host} state={state} stats={view} />)
  expect(screen.getAllByRole('article')).toHaveLength(5)
  fireEvent.keyDown(screen.getByRole('button', { name: 'Show Alpha roster' }), { key: 'Escape' })
  expect(view.select).toHaveBeenCalledWith(null)
  page.rerender(<DesktopRosterOverlay host={{ ...host, authorization: null }} state={state} stats={view} />)
  expect(screen.queryAllByRole('article')).toHaveLength(0)
})

it('mobile keeps team controls available and dismisses the list', () => {
  const host = { authorization: auth, visible: true, highlighted: false, surface: 'mobile' as const }
  render(<MobileRosterView host={host} state={state} stats={view} />)
  expect(screen.getAllByRole('article')).toHaveLength(5)
  fireEvent.click(screen.getByText('Bravo'))
  expect(view.select).toHaveBeenCalledWith(2)
  fireEvent.click(screen.getByText('Close team list'))
  expect(view.select).toHaveBeenCalledWith(null)
})


it.each(['desktop', 'mobile'] as const)('labels the demo on %s even outside native highlight', surface => {
  const host = { authorization: auth, visible: true, highlighted: false, surface }
  const stats = { ...view, publication: { ...published, demo_expires_at_ms: Date.now() + 1800000 } }
  render(surface === 'desktop' ? <DesktopRosterOverlay host={host} stats={stats} />
    : <MobileRosterView host={host} stats={stats} />)
  expect(screen.getByText('Demo · Sample statistics')).toBeTruthy()
  expect(screen.getByRole('heading', { name: 'Demo · Alpha' })).toBeTruthy()
  expect(screen.getAllByRole('article')).toHaveLength(5)
})

const complete = {
  ...team.players[0], nickname: 'Complete', recent: ['L', 'W', 'L', 'W', 'L'],
  metrics: { ...team.players[0].metrics, kills: { count: 30, value: 14.5 } },
  maps: [{ ...team.players[0].maps[0], matches: 16, rating: { value: 1.66, count: 14 } }],
}
const interrupted = {
  ...team.players[1], nickname: 'Interrupted', recent: [],
  metrics: { ...team.players[1].metrics, kills: { count: null, value: null } },
  maps: [{ ...team.players[1].maps[0], matches: null, rating: { count: null, value: null } }],
}
const short = {
  ...team.players[2], nickname: 'Short', recent: ['W', 'L', 'D', null, 'W'],
  metrics: { ...team.players[2].metrics, wins: { count: 12, value: 50 } },
  maps: [{ ...team.players[2].maps[0], matches: 12 }],
}
const empty = {
  ...team.players[3], nickname: 'Empty', recent: [],
  metrics: Object.fromEntries(Object.keys(team.players[3].metrics).map(name => [name, { count: 0, value: null }])),
}
const first = { ...team, players: [complete, interrupted, short, empty, team.players[4]] }
const second = { ...team, team_position: 2, linked_faceit_player_id: null,
  players: team.players.map(player => ({ ...player, nickname: 'Opponent' })) }

it.each(['desktop', 'mobile'] as const)('keeps independent %s selections and fences old responses', async surface => {
  vi.useFakeTimers()
  let publication: Publication = published
  let delayed = false
  let finish!: (response: Response) => void
  const api = createStatsApi('https://example.org', async input => {
    const path = String(input)
    if (!path.includes('/teams/')) return Response.json(publication)
    if (delayed) return new Promise<Response>(resolve => { finish = resolve })
    return Response.json(path.includes('/teams/1') ? first : second)
  })
  function Viewer({ channelId = 'a' }: { channelId?: string }) {
    const host = { visible: true, highlighted: true, surface, authorization: { ...auth, channelId } }
    const stats = useStatsController(api, host)
    return surface === 'desktop' ? <DesktopRosterOverlay host={host} stats={stats} />
      : <MobileRosterView host={host} stats={stats} />
  }
  const a = render(<Viewer />)
  const b = render(<Viewer />)
  const left = within(a.container)
  const right = within(b.container)
  const select = (viewer: typeof left, name: RegExp) => fireEvent.click(viewer.getByRole('button', { name }))
  const poll = () => act(async () => { await vi.advanceTimersByTimeAsync(3000) })
  try {
    await act(async () => {})
    await act(async () => { select(left, /Alpha/); select(right, /Bravo/) })
    const full = within(left.getByRole('article', { name: 'Complete' }))
    expect(full.getByLabelText('Recent results').textContent).toBe('LWLWL')
    expect(full.getByText('DUS').parentElement?.textContent).toContain('DUS 16 1,66 (14)')
    expect(full.getByText('15/0/0').parentElement?.textContent).toContain('n 30/1/1')
    const partial = within(left.getByRole('article', { name: 'Interrupted' }))
    expect(partial.getByText('DUS').parentElement?.textContent).toContain('DUS — —')
    expect(partial.getByText('—/0/0')).toBeDefined()
    const shortCard = within(left.getByRole('article', { name: 'Short' }))
    expect(shortCard.getByLabelText('Recent results').textContent).toBe('WLD—W')
    expect(shortCard.getByText('50 %').parentElement?.textContent).toContain('n 12')
    expect(shortCard.getByText('DUS').parentElement?.textContent).toContain('DUS 12 —')
    const emptyCard = within(left.getByRole('article', { name: 'Empty' }))
    expect(emptyCard.getByText('DUS').parentElement?.textContent).toContain('DUS 0 — (0)')
    expect(emptyCard.getByLabelText('Recent results').textContent).toBe('—')
    expect(emptyCard.getByText('—/—/—').parentElement?.textContent).toContain('n 0/0/0')
    expect(right.getAllByRole('article', { name: 'Opponent' })).toHaveLength(5)
    // Cancellation and substitution preserve the same publication.
    await poll()
    expect(left.getAllByRole('article')).toHaveLength(5)
    if (surface === 'desktop') fireEvent.keyDown(left.getByRole('button', { name: /Alpha/ }), { key: 'Escape' })
    else select(left, /Close team list/)
    expect(left.queryAllByRole('article')).toHaveLength(0)
    expect(right.getAllByRole('article')).toHaveLength(5)
    delayed = true
    select(left, /Bravo/)
    publication = { link_token: 'link', state: 'loading', generation: 2, faceit_match_id: 'next' }
    await poll()
    await act(async () => finish(Response.json(second)))
    expect(left.queryAllByRole('article')).toHaveLength(0)
    expect(right.queryAllByRole('article')).toHaveLength(0)
    expect(left.getByText('Preparing team statistics…')).toBeDefined()
    publication = { ...published, generation: 2, faceit_match_id: 'next' }
    await poll()
    expect(left.getByRole('button', { name: /Alpha/ }).getAttribute('aria-expanded')).toBe('false')
    select(left, /Alpha/)
    await act(async () => a.rerender(<Viewer channelId="b" />))
    await act(async () => finish(Response.json({ ...first, generation: 2, faceit_match_id: 'next' })))
    expect(left.queryAllByRole('article')).toHaveLength(0)
    expect(left.getByRole('button', { name: /Alpha/ }).getAttribute('aria-expanded')).toBe('false')
  } finally {
    a.unmount()
    b.unmount()
    vi.useRealTimers()
  }
})
