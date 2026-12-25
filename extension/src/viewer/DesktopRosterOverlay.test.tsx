// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import * as Desktop from './DesktopRosterOverlay'
import type { RosterControllerState } from './useRosterController'
import type { ViewerHostContext } from './hostContext'

const host: ViewerHostContext = {
  surface: 'desktop', visible: true, highlighted: false,
  authorization: { channelId: 'a', role: 'viewer', token: 'current' },
}

function state(revision = 1, match = 'm'): RosterControllerState {
  return { revision, status: 'ready', snapshot: { state: 'available', grace_remaining_ms: null, roster: {
    faceit_match_id: match, linked_faceit_player_id: 'p1-2',
    teams: ([1, 2] as const).map(team => ({
      team_position: team, team_name: 'Fixture Team ' + team,
      players: Array.from({ length: 5 }, (_, i) => ({ faceit_player_id: 'p' + team + '-' + i, nickname: 'Player ' + team + '-' + i })),
    })),
  } } }
}

afterEach(cleanup)

test('two edge controls show exactly five ordered players on hover and close on exit', () => {
  expect(Desktop, 'Desktop roster overlay missing').toBeDefined()
  render(<Desktop.DesktopRosterOverlay host={host} state={state()} />)
  const first = screen.getByRole('button', { name: 'Show Fixture Team 1 roster' })
  const second = screen.getByRole('button', { name: 'Show Fixture Team 2 roster' })
  expect(first.getAttribute('aria-expanded')).toBe('false')
  expect(second.getAttribute('aria-expanded')).toBe('false')
  fireEvent.pointerEnter(first)
  const list = screen.getByRole('list')
  expect(within(list).getAllByRole('listitem').map(item => item.textContent)).toEqual([
    'Player 1-0', 'Player 1-1', 'Player 1-2Linked player', 'Player 1-3', 'Player 1-4',
  ])
  expect(first.getAttribute('aria-expanded')).toBe('true')
  fireEvent.pointerEnter(list)
  expect(screen.getByRole('list')).toBe(list)
  fireEvent.pointerLeave(first.parentElement!)
  expect(screen.queryByRole('list')).toBeNull()
  expect(screen.getByRole('button', { name: 'Show Fixture Team 2 roster' })).toBe(second)
})

test('fresh revision closes panels, deliberate keyboard selection and escape work', () => {
  const { rerender } = render(<Desktop.DesktopRosterOverlay host={host} state={state()} />)
  const first = screen.getByRole('button', { name: 'Show Fixture Team 1 roster' })
  fireEvent.focus(first)
  expect(screen.getByRole('list')).toBeTruthy()
  fireEvent.keyDown(first, { key: 'Escape' })
  expect(screen.queryByRole('list')).toBeNull()
  fireEvent.click(first)
  expect(screen.getByRole('list')).toBeTruthy()
  rerender(<Desktop.DesktopRosterOverlay host={host} state={state(2, 'new')} />)
  expect(screen.queryByRole('list')).toBeNull()
  rerender(<Desktop.DesktopRosterOverlay host={host} state={{ revision: 3, status: 'read_error', snapshot: null }} />)
  expect(screen.queryByRole('button')).toBeNull()
  expect(screen.queryByRole('alert')).toBeNull()
})

test('native highlight gates safe status while grace preserves controls', () => {
  const grace: RosterControllerState = { ...state(), snapshot: {
    state: 'temporarily_unavailable', roster: state().snapshot!.roster!, grace_remaining_ms: 1000, grace_started_at_ms: 100,
  } }
  const { rerender } = render(<Desktop.DesktopRosterOverlay host={host} state={grace} />)
  expect(screen.getAllByRole('button')).toHaveLength(2)
  expect(screen.queryByRole('alert')).toBeNull()
  rerender(<Desktop.DesktopRosterOverlay host={{ ...host, highlighted: true }} state={grace} />)
  expect(screen.getByText(/Last confirmed roster is still available/)).toBeTruthy()
  rerender(<Desktop.DesktopRosterOverlay host={{ ...host, highlighted: true, visible: false }} state={grace} />)
  expect(screen.queryByRole('button')).toBeNull()
  expect(screen.queryByText(/Last confirmed roster/)).toBeNull()
})



test('independent viewers do not share open team selection', () => {
  const first = render(<Desktop.DesktopRosterOverlay host={host} state={state()} />)
  const second = render(<Desktop.DesktopRosterOverlay host={host} state={state()} />)
  fireEvent.pointerEnter(within(first.container).getByRole('button', { name: 'Show Fixture Team 1 roster' }))
  expect(within(first.container).getByRole('list')).toBeTruthy()
  expect(within(second.container).queryByRole('list')).toBeNull()
})
