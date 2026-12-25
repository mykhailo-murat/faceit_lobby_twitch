// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import * as Mobile from './MobileRosterView'
import type { RosterControllerState } from './useRosterController'
import type { ViewerHostContext } from './hostContext'

const host: ViewerHostContext = {
  surface: 'mobile', visible: true, highlighted: false,
  authorization: { channelId: 'a', role: 'viewer', token: 'current' },
}
function state(revision = 1): RosterControllerState {
  return { revision, status: 'ready', snapshot: { state: 'available', grace_remaining_ms: null, roster: {
    faceit_match_id: 'match-' + revision, linked_faceit_player_id: 'p2-2',
    teams: ([1, 2] as const).map(team => ({
      team_position: team, team_name: team === 1 ? 'Fixture Team 1' : null,
      players: Array.from({ length: 5 }, (_, i) => ({ faceit_player_id: 'p' + team + '-' + i, nickname: 'Player ' + team + '-' + i })),
    })),
  } } }
}

afterEach(cleanup)

test('tap, switch, retap and close one complete mobile list', () => {
  expect(Mobile, 'Mobile roster view missing').toBeDefined()
  render(<Mobile.MobileRosterView host={host} state={state()} />)
  expect(screen.getByRole('heading', { name: 'FACEIT teams' })).toBeTruthy()
  const first = screen.getByRole('button', { name: 'Fixture Team 1' })
  const second = screen.getByRole('button', { name: 'Team 2' })
  expect(first.getAttribute('aria-expanded')).toBe('false')
  expect(screen.queryByRole('list')).toBeNull()
  fireEvent.click(first)
  expect(screen.getAllByRole('listitem')).toHaveLength(5)
  expect(first.getAttribute('aria-expanded')).toBe('true')
  fireEvent.click(second)
  expect(screen.getAllByRole('list')).toHaveLength(1)
  expect(screen.getAllByRole('listitem')).toHaveLength(5)
  expect(screen.getByText('Linked player')).toBeTruthy()
  expect(screen.queryByText('Player 1-0')).toBeNull()
  fireEvent.click(second)
  expect(screen.queryByRole('list')).toBeNull()
  fireEvent.click(first)
  fireEvent.click(screen.getByRole('button', { name: 'Close team list' }))
  expect(screen.queryByRole('list')).toBeNull()
})

test('grace keeps selection; replacement, invalidation and hide/reopen clear it', () => {
  const { rerender } = render(<Mobile.MobileRosterView host={host} state={state()} />)
  fireEvent.click(screen.getByRole('button', { name: 'Team 2' }))
  const grace: RosterControllerState = { ...state(), snapshot: {
    state: 'temporarily_unavailable', roster: state().snapshot!.roster!, grace_remaining_ms: 1, grace_started_at_ms: 100,
  } }
  rerender(<Mobile.MobileRosterView host={host} state={grace} />)
  expect(screen.getByRole('list')).toBeTruthy()
  expect(screen.getByText(/Last confirmed roster/)).toBeTruthy()
  rerender(<Mobile.MobileRosterView host={host} state={state(2)} />)
  expect(screen.queryByRole('list')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Team 2' }))
  rerender(<Mobile.MobileRosterView host={{ ...host, visible: false }} state={state(2)} />)
  expect(screen.queryByRole('heading')).toBeNull()
  rerender(<Mobile.MobileRosterView host={host} state={state(3)} />)
  expect(screen.queryByRole('list')).toBeNull()
  rerender(<Mobile.MobileRosterView host={host} state={{ status: 'ready', revision: 4, snapshot: {
    state: 'temporarily_unavailable', roster: null, grace_remaining_ms: null,
  } }} />)
  expect(screen.queryByRole('button')).toBeNull()
  expect(screen.getByText('FACEIT roster is temporarily unavailable.')).toBeTruthy()
})

test.each([
  ['unconfigured', 'No FACEIT profile linked.'], ['no_match', 'No current match.'],
  ['preparing', 'Waiting for gameplay.'], ['invalid_roster', 'No eligible roster.'],
] as const)('ordinary state %s has no roster controls', (status, copy) => {
  render(<Mobile.MobileRosterView host={host} state={{ status: 'ready', revision: 1, snapshot: {
    state: status, roster: null, grace_remaining_ms: null,
  } }} />)
  expect(screen.getByText(copy)).toBeTruthy()
  expect(screen.queryByRole('button')).toBeNull()
})

test('independent mobile viewers maintain separate selections', () => {
  const first = render(<Mobile.MobileRosterView host={host} state={state()} />)
  const second = render(<Mobile.MobileRosterView host={host} state={state()} />)
  fireEvent.click(within(first.container).getByRole('button', { name: 'Team 2' }))
  expect(within(first.container).getByRole('list')).toBeTruthy()
  expect(within(second.container).queryByRole('list')).toBeNull()
})
