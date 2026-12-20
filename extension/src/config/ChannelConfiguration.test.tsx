// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { ApiError, type ChannelApi, type LinkState } from './api'
import { ChannelConfiguration } from './ChannelConfiguration'

afterEach(cleanup)

const auth = { channelId: 'a', role: 'broadcaster', token: 'fixture-token' }
const link = {
  twitch_channel_id: 'a', faceit_player_id: 'p', faceit_nickname: 'FixturePlayer',
  faceit_profile_url: 'https://www.faceit.com/en/players/FixturePlayer',
}

function client(): ChannelApi {
  return { read: vi.fn(), preview: vi.fn(), confirm: vi.fn(), unlink: vi.fn() }
}

test('loads a linked profile with the uniform prerequisite', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  expect(await screen.findByText('FixturePlayer')).toBeTruthy()
  expect(screen.getByText('Live match tracking during testing requires manual enrollment.')).toBeTruthy()
  expect(screen.getByRole('link', { name: /View FACEIT profile/i }).getAttribute('href')).toBe(link.faceit_profile_url)
})

test('failed load offers retry and only a confirmed empty read displays unconfigured', async () => {
  const api = client()
  vi.mocked(api.read).mockRejectedValueOnce(new Error()).mockResolvedValueOnce({ link: null })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  const retry = await screen.findByRole('button', { name: 'Retry' })
  expect(screen.queryByText(/No FACEIT profile linked/i)).toBeNull()
  fireEvent.click(retry)
  expect(await screen.findByText(/No FACEIT profile linked/i)).toBeTruthy()
})

test('authorization change hides obsolete content and ignores late reads', async () => {
  const api = client()
  let finish!: (state: LinkState) => void
  vi.mocked(api.read).mockImplementation(() => new Promise(resolve => { finish = resolve }))
  const view = render(<ChannelConfiguration api={api} authorization={auth} />)
  view.rerender(<ChannelConfiguration api={api} authorization={{ ...auth, role: 'viewer' }} />)
  expect(screen.getByText(/Configuration access denied/i)).toBeTruthy()
  await act(async () => finish({ link }))
  expect(screen.queryByText('FixturePlayer')).toBeNull()
  expect(screen.queryByRole('button', { name: 'Change profile' })).toBeNull()
})

test('fresh authorization after token denial reads without replay', async () => {
  const api = client()
  vi.mocked(api.read).mockRejectedValueOnce(new ApiError('channel_links.invalid_token', 'Denied'))
    .mockResolvedValueOnce({ link })
  const view = render(<ChannelConfiguration api={api} authorization={auth} />)
  expect(await screen.findByText(/Twitch authorization unavailable/i)).toBeTruthy()
  view.rerender(<ChannelConfiguration api={api} authorization={{ ...auth, token: 'new-token' }} />)
  expect(await screen.findByText('FixturePlayer')).toBeTruthy()
  expect(api.read).toHaveBeenCalledTimes(2)
  expect(api.confirm).not.toHaveBeenCalled()
})
