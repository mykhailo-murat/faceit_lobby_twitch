// @vitest-environment jsdom
import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { ApiError, type ChannelApi, type LinkState, type Preview } from './api'
import { ChannelConfiguration } from './ChannelConfiguration'

afterEach(cleanup)

const auth = { channelId: 'a', role: 'broadcaster', token: 'fixture-token' }
const link = {
  twitch_channel_id: 'a', faceit_player_id: 'p', faceit_nickname: 'FixturePlayer',
  faceit_profile_url: 'https://www.faceit.com/en/players/FixturePlayer',
}

function client(): ChannelApi {
  return { demo: vi.fn().mockResolvedValue(null), read: vi.fn(), preview: vi.fn(), confirm: vi.fn(), unlink: vi.fn() }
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


const candidate = { faceit_player_id: 'q', faceit_nickname: 'Candidate',
  faceit_profile_url: 'https://www.faceit.com/en/players/Candidate' }
const eligible: Preview = { profile: candidate, cs2_eligible: true, preview_proof: 'fixture-proof',
  preview_expires_at: new Date(Date.now() + 600_000).toISOString() }

test('search displays eligible preview and edit or cancellation invalidates it', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  vi.mocked(api.preview).mockResolvedValue(eligible)
  render(<ChannelConfiguration api={api} authorization={auth} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Change profile' }))
  const input = screen.getByLabelText('FACEIT nickname')
  fireEvent.change(input, { target: { value: ' Candidate ' } })
  fireEvent.click(screen.getByRole('button', { name: 'Search' }))
  expect(await screen.findByText('Candidate')).toBeTruthy()
  expect(api.preview).toHaveBeenCalledWith(auth, 'Candidate')
  expect(screen.getByText('FixturePlayer')).toBeTruthy()
  fireEvent.change(input, { target: { value: 'Other' } })
  expect(screen.queryByText('Candidate')).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Cancel change' }))
  expect(screen.getByText('FixturePlayer')).toBeTruthy()
  expect(api.confirm).not.toHaveBeenCalled()
})

test('blank and failed searches offer correction; ineligible preview cannot be confirmed', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link: null })
  vi.mocked(api.preview).mockRejectedValueOnce(new ApiError('channel_links.provider_timeout', 'Timeout'))
    .mockResolvedValueOnce({ profile: candidate, cs2_eligible: false })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  const search = await screen.findByRole('button', { name: 'Search' })
  fireEvent.click(search)
  expect(await screen.findByText('Enter a valid FACEIT nickname.')).toBeTruthy()
  expect(api.preview).not.toHaveBeenCalled()
  fireEvent.change(screen.getByLabelText('FACEIT nickname'), { target: { value: 'Candidate' } })
  fireEvent.click(search)
  expect(await screen.findByText('FACEIT check timed out. Try again.')).toBeTruthy()
  fireEvent.click(search)
  expect(await screen.findByText(/A linked CS2 account is required/i)).toBeTruthy()
  expect((screen.getByRole('button', { name: 'Confirm profile' }) as HTMLButtonElement).disabled).toBe(true)
})

test('superseded lookup results never restore old candidates', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link: null })
  let first!: (result: Preview) => void
  vi.mocked(api.preview).mockImplementationOnce(() => new Promise(resolve => { first = resolve }))
    .mockResolvedValueOnce({ ...eligible, profile: { ...candidate, faceit_nickname: 'Current' } })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  const input = await screen.findByLabelText('FACEIT nickname')
  fireEvent.change(input, { target: { value: 'Candidate' } })
  fireEvent.click(screen.getByRole('button', { name: 'Search' }))
  fireEvent.change(input, { target: { value: 'Current' } })
  fireEvent.click(screen.getByRole('button', { name: 'Search' }))
  expect(await screen.findByText('Current')).toBeTruthy()
  await act(async () => first(eligible))
  expect(screen.queryByText('Candidate')).toBeNull()
})


const confirmed = { ...candidate, twitch_channel_id: 'a' }

async function selectCandidate(api: ChannelApi) {
  vi.mocked(api.preview).mockResolvedValue(eligible)
  fireEvent.click(await screen.findByRole('button', { name: 'Change profile' }))
  fireEvent.change(screen.getByLabelText('FACEIT nickname'), { target: { value: 'Candidate' } })
  fireEvent.click(screen.getByRole('button', { name: 'Search' }))
  return screen.findByRole('button', { name: 'Confirm profile' })
}

test('explicit confirmation keeps the original visible while pending and then shows the committed result', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  let finish!: (state: LinkState) => void
  vi.mocked(api.confirm).mockImplementation(() => new Promise(resolve => { finish = resolve }))
  render(<ChannelConfiguration api={api} authorization={auth} />)
  const button = await selectCandidate(api)
  expect(api.confirm).not.toHaveBeenCalled()
  fireEvent.click(button)
  expect(api.confirm).toHaveBeenCalledWith(auth, 'q', 'fixture-proof')
  expect((button as HTMLButtonElement).disabled).toBe(true)
  expect(screen.getByText('FixturePlayer')).toBeTruthy()
  await act(async () => finish({ link: confirmed }))
  expect(await screen.findByText('Profile saved.')).toBeTruthy()
  expect(screen.queryByText('FixturePlayer')).toBeNull()
  expect(screen.getByText('Candidate')).toBeTruthy()
})

test('known confirmation failure retains link and current preview for explicit retry', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  vi.mocked(api.confirm).mockRejectedValueOnce(new ApiError('channel_links.storage_write_failed', 'Failed'))
    .mockResolvedValueOnce({ link: confirmed })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  fireEvent.click(await selectCandidate(api))
  expect(await screen.findByText('Could not save the profile. Try again.')).toBeTruthy()
  expect(screen.getByText('FixturePlayer')).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Confirm profile' }))
  expect(await screen.findByText('Profile saved.')).toBeTruthy()
  expect(api.read).toHaveBeenCalledTimes(1)
})

test('ambiguous confirmation reads actual state and preserves the earlier unknown result', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValueOnce({ link })
    .mockRejectedValueOnce(new Error()).mockResolvedValueOnce({ link: confirmed })
  vi.mocked(api.confirm).mockRejectedValueOnce(new ApiError('unknown_result', 'Unknown', true))
  render(<ChannelConfiguration api={api} authorization={auth} />)
  fireEvent.click(await selectCandidate(api))
  expect(await screen.findByText(/Could not check current channel configuration/)).toBeTruthy()
  expect(screen.getByText(/The previous operation result is unknown/i)).toBeTruthy()
  expect(screen.queryByRole('button', { name: 'Confirm profile' })).toBeNull()
  fireEvent.click(screen.getByRole('button', { name: 'Check again' }))
  expect(await screen.findByText('Candidate')).toBeTruthy()
  expect(screen.getByText(/The previous operation result is unknown/i)).toBeTruthy()
  expect(screen.queryByText('Profile saved.')).toBeNull()
  expect(api.confirm).toHaveBeenCalledTimes(1)
})


test('unlink dialog names the current player, cancel restores focus, and explicit unlink clears the state', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  vi.mocked(api.unlink).mockResolvedValue({ link: null })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  const unlinkButton = await screen.findByRole('button', { name: 'Unlink' })
  fireEvent.click(unlinkButton)
  expect(screen.getByRole('dialog', { name: 'Unlink FACEIT profile?' })).toBeTruthy()
  const cancel = screen.getByRole('button', { name: 'Cancel' })
  expect(document.activeElement).toBe(cancel)
  fireEvent.click(cancel)
  expect(api.unlink).not.toHaveBeenCalled()
  expect(document.activeElement).toBe(unlinkButton)
  fireEvent.click(unlinkButton)
  fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
  expect(await screen.findByText('Profile unlinked.')).toBeTruthy()
  expect(api.unlink).toHaveBeenCalledWith(auth, 'p')
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(screen.getByText(/No FACEIT profile linked/i)).toBeTruthy()
})

test('stale unlink updates the displayed current profile and requires fresh confirmation', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  vi.mocked(api.unlink).mockRejectedValueOnce(new ApiError('channel_links.stale_unlink', 'Changed', false,
    undefined, confirmed)).mockResolvedValueOnce({ link: null })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Unlink' }))
  fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
  expect(await screen.findByText(/The linked profile has changed/i)).toBeTruthy()
  expect(screen.getByText('Candidate')).toBeTruthy()
  expect(api.unlink).toHaveBeenCalledTimes(1)
  fireEvent.click(screen.getByRole('button', { name: 'Unlink' }))
  fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
  expect(await screen.findByText('Profile unlinked.')).toBeTruthy()
  expect(api.unlink).toHaveBeenLastCalledWith(auth, 'q')
})

test('lost unlink response reconciles without repeating removal', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValueOnce({ link }).mockResolvedValueOnce({ link: null })
  vi.mocked(api.unlink).mockRejectedValue(new ApiError('unknown_result', 'Unknown', true))
  render(<ChannelConfiguration api={api} authorization={auth} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Unlink' }))
  fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
  expect(await screen.findByText(/The previous operation result is unknown/i)).toBeTruthy()
  expect(await screen.findByText(/No FACEIT profile linked/i)).toBeTruthy()
  expect(screen.queryByText('Profile unlinked.')).toBeNull()
  expect(api.unlink).toHaveBeenCalledTimes(1)
})


test('expiry removes a preview, but an already pending confirmation handles its result', async () => {
  vi.useFakeTimers()
  try {
    const api = client()
    vi.mocked(api.read).mockResolvedValue({ link })
    const expires = () => ({ ...eligible, preview_expires_at: new Date(Date.now() + 1000).toISOString() })
    vi.mocked(api.preview).mockImplementation(async () => expires())
    let finish!: (state: LinkState) => void
    vi.mocked(api.confirm).mockImplementation(() => new Promise(resolve => { finish = resolve }))
    await act(async () => { render(<ChannelConfiguration api={api} authorization={auth} />) })
    fireEvent.click(screen.getByRole('button', { name: 'Change profile' }))
    fireEvent.change(screen.getByLabelText('FACEIT nickname'), { target: { value: 'Candidate' } })
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Search' })) })
    expect(screen.getByText('Candidate')).toBeTruthy()
    await act(async () => { vi.advanceTimersByTime(1001) })
    expect(screen.queryByText('Candidate')).toBeNull()
    expect(screen.getByText('Search again to select a current profile.')).toBeTruthy()
    await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Search' })) })
    fireEvent.click(screen.getByRole('button', { name: 'Confirm profile' }))
    await act(async () => { vi.advanceTimersByTime(1001) })
    expect(screen.getByText('Verifying and saving…')).toBeTruthy()
    await act(async () => finish({ link: confirmed }))
    expect(screen.getByText('Profile saved.')).toBeTruthy()
  } finally {
    vi.useRealTimers()
  }
})

test('known unlink failure preserves the saved link and requires a fresh explicit retry', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  vi.mocked(api.unlink).mockRejectedValueOnce(new ApiError('channel_links.storage_write_failed', 'Failed'))
    .mockResolvedValueOnce({ link: null })
  render(<ChannelConfiguration api={api} authorization={auth} />)
  fireEvent.click(await screen.findByRole('button', { name: 'Unlink' }))
  fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
  expect(await screen.findByText('Unlink failed. Confirm removal again to retry.')).toBeTruthy()
  expect(screen.getByText('FixturePlayer')).toBeTruthy()
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(api.unlink).toHaveBeenCalledTimes(1)
  fireEvent.click(screen.getByRole('button', { name: 'Unlink' }))
  fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
  expect(await screen.findByText('Profile unlinked.')).toBeTruthy()
})


test.each(['invalid_request', 'invalid_preview', 'preview_expired', 'player_id_mismatch', 'cs2_required'])(
  'confirmation rejection %s prevents reuse without a fresh lookup', async code => {
    const api = client()
    vi.mocked(api.read).mockResolvedValue({ link })
    vi.mocked(api.confirm).mockRejectedValue(new ApiError('channel_links.' + code, 'Rejected'))
    render(<ChannelConfiguration api={api} authorization={auth} />)
    fireEvent.click(await selectCandidate(api))
    if (code === 'cs2_required') {
      expect(await screen.findByText(/A linked CS2 account is required/i)).toBeTruthy()
      expect((screen.getByRole('button', { name: 'Confirm profile' }) as HTMLButtonElement).disabled).toBe(true)
    } else {
      expect(await screen.findByText(/Search again/)).toBeTruthy()
      expect(screen.queryByRole('button', { name: 'Confirm profile' })).toBeNull()
    }
    expect(screen.getByText('FixturePlayer')).toBeTruthy()
    expect(api.confirm).toHaveBeenCalledTimes(1)
  })

test('explicitly canceling the initial pending lookup ignores its late result', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link: null })
  let finish!: (preview: Preview) => void
  vi.mocked(api.preview).mockImplementation(() => new Promise(resolve => { finish = resolve }))
  render(<ChannelConfiguration api={api} authorization={auth} />)
  const input = await screen.findByLabelText('FACEIT nickname')
  fireEvent.change(input, { target: { value: 'Candidate' } })
  fireEvent.click(screen.getByRole('button', { name: 'Search' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Cancel search' }))
  expect(screen.queryByText('Checking FACEIT…')).toBeNull()
  await act(async () => finish(eligible))
  expect(screen.queryByText('Candidate')).toBeNull()
  expect((screen.getByRole('button', { name: 'Search' }) as HTMLButtonElement).disabled).toBe(false)
  expect(document.activeElement).toBe(input)
})

test.each(['rate_limit_exceeded', 'provider_rate_limited'])(
  'lookup quota %s preserves visible guidance while editing until expiry', async code => {
    vi.useFakeTimers()
    try {
      const api = client()
      vi.mocked(api.read).mockResolvedValue({ link: null })
      vi.mocked(api.preview).mockRejectedValueOnce(new ApiError('channel_links.' + code, 'Wait', false, 10))
      await act(async () => { render(<ChannelConfiguration api={api} authorization={auth} />) })
      const input = screen.getByLabelText('FACEIT nickname')
      fireEvent.change(input, { target: { value: 'Candidate' } })
      await act(async () => { fireEvent.click(screen.getByRole('button', { name: 'Search' })) })
      fireEvent.change(input, { target: { value: 'Other' } })
      expect(screen.getByText(/10 seconds/i)).toBeTruthy()
      expect((screen.getByRole('button', { name: 'Search' }) as HTMLButtonElement).disabled).toBe(true)
      await act(async () => { vi.advanceTimersByTime(10_000) })
      expect(screen.queryByText(/10 seconds/i)).toBeNull()
      expect((screen.getByRole('button', { name: 'Search' }) as HTMLButtonElement).disabled).toBe(false)
    } finally { vi.useRealTimers() }
  })

test('confirmation quota remains visible after canceling the selection', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  vi.mocked(api.confirm).mockRejectedValue(new ApiError('channel_links.provider_rate_limited', 'Wait', false, 20))
  render(<ChannelConfiguration api={api} authorization={auth} />)
  fireEvent.click(await selectCandidate(api))
  expect(await screen.findByText(/20 seconds/i)).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Cancel change' }))
  expect(screen.getByText(/20 seconds/i)).toBeTruthy()
  fireEvent.click(screen.getByRole('button', { name: 'Change profile' }))
  expect((screen.getByRole('button', { name: 'Search' }) as HTMLButtonElement).disabled).toBe(true)
})

test('unlink dialog contains focus, ignores dismissal while pending and focuses new input on success', async () => {
  const api = client()
  vi.mocked(api.read).mockResolvedValue({ link })
  let finish!: (state: LinkState) => void
  vi.mocked(api.unlink).mockImplementation(() => new Promise(resolve => { finish = resolve }))
  render(<ChannelConfiguration api={api} authorization={auth} />)
  const opener = await screen.findByRole('button', { name: 'Unlink' })
  fireEvent.click(opener)
  const dialog = screen.getByRole('dialog')
  const cancel = screen.getByRole('button', { name: 'Cancel' })
  const submit = screen.getByRole('button', { name: 'Unlink profile' })
  expect(document.activeElement).toBe(cancel)
  fireEvent.keyDown(cancel, { key: 'Tab', shiftKey: true })
  expect(document.activeElement).toBe(submit)
  fireEvent.keyDown(submit, { key: 'Tab' })
  expect(document.activeElement).toBe(cancel)
  fireEvent.keyDown(dialog, { key: 'Escape' })
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(document.activeElement).toBe(opener)
  fireEvent.click(opener)
  fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
  fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })
  expect(screen.getByRole('dialog')).toBeTruthy()
  expect((screen.getByRole('button', { name: 'Cancel' }) as HTMLButtonElement).disabled).toBe(true)
  await act(async () => finish({ link: null }))
  expect(screen.queryByRole('dialog')).toBeNull()
  expect(document.activeElement).toBe(screen.getByLabelText('FACEIT nickname'))
})
