// @vitest-environment jsdom
import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test } from 'vitest'
import { RosterStatus } from './RosterStatus'
import type { ViewerHostContext } from './hostContext'
import type { RosterControllerState } from './useRosterController'

const host: ViewerHostContext = {
  surface: 'desktop', visible: true, highlighted: true, authorization: null,
}

afterEach(cleanup)

test.each([
  ['invalid_authorization', 'Twitch authorization unavailable.'],
  ['denied', 'Roster access denied for this channel.'],
  ['read_error', 'Roster is temporarily unavailable.'],
  ['rate_limited', 'Roster is temporarily unavailable. Retrying after the read limit clears.'],
] as const)('shows only safe highlighted copy for %s', (status, copy) => {
  const state: RosterControllerState = { status, revision: 1, snapshot: null }
  const { rerender } = render(<RosterStatus host={host} state={state} />)
  expect(screen.getByText(copy)).toBeTruthy()
  rerender(<RosterStatus host={{ ...host, highlighted: false }} state={state} />)
  expect(screen.queryByText(copy)).toBeNull()
  rerender(<RosterStatus host={{ ...host, surface: 'mobile', highlighted: false }} state={state} />)
  expect(screen.getByText(copy)).toBeTruthy()
})

test('ordinary empty states have no temporary notice', () => {
  const { rerender } = render(<RosterStatus host={host} state={{ status: 'pending', snapshot: null, revision: 0 }} />)
  for (const state of ['unconfigured', 'no_match', 'preparing', 'invalid_roster'] as const) {
    rerender(<RosterStatus host={host} state={{
      status: 'ready', snapshot: { state, roster: null, grace_remaining_ms: null }, revision: 1,
    }} />)
    expect(screen.queryByRole('alert')).toBeNull()
    expect(screen.queryByRole('status')).toBeNull()
  }
})
