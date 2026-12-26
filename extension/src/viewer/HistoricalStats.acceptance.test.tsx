// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { DesktopRosterOverlay } from './DesktopRosterOverlay'
import { MobileRosterView } from './MobileRosterView'
import { published, team } from './statsApi.test'
import type { StatsView } from './useStatsController'

afterEach(cleanup)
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
