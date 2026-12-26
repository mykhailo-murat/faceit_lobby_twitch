// @vitest-environment jsdom
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { cleanup, fireEvent, render, waitFor, within, type RenderResult } from '@testing-library/react'
import { expect, test } from 'vitest'
import { createChannelApi } from '../config/api'
import type { AuthorizationContext } from '../shared/twitchAuthorization'
import { createRosterApi, type RosterApi } from './api'
import { DesktopRosterOverlay } from './DesktopRosterOverlay'
import { MobileRosterView } from './MobileRosterView'
import { useRosterController } from './useRosterController'
import type { ViewerHostContext, ViewerSurface } from './hostContext'

type Fixture = {
  origin: string
  owner: AuthorizationContext
  other: AuthorizationContext
  viewer: AuthorizationContext
  otherViewer: AuthorizationContext
  nonparticipant: AuthorizationContext
  nonparticipantViewer: AuthorizationContext
  webhookToken: string
}

function SessionView({ api, host }: { api: RosterApi; host: ViewerHostContext }) {
  const state = useRosterController(api, host)
  return host.surface === 'desktop'
    ? <DesktopRosterOverlay host={host} state={state} />
    : <MobileRosterView host={host} state={state} />
}

type Session = { host: ViewerHostContext; view: RenderResult }

function teamButton(session: Session, team: 1 | 2 = 1) {
  return within(session.view.container).getByRole('button', {
    name: session.host.surface === 'desktop' ? 'Show Team ' + team + ' roster' : 'Team ' + team,
  })
}

function p95(samples: number[]) {
  return [...samples].sort((a, b) => a - b)[Math.ceil(samples.length * 0.95) - 1]
}

async function withFixture(exercise: (fixture: Fixture) => Promise<void>) {
  const backend = resolve(process.cwd(), existsSync(resolve(process.cwd(), 'backend')) ? 'backend' : '../backend')
  const pythonPath = join(backend, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  const python = process.env.FACEIT_TEST_PYTHON ?? (existsSync(pythonPath) ? pythonPath : 'python')
  const directory = await mkdtemp(join(tmpdir(), 'faceit-roster-ui-'))
  const script = join(backend, 'tests/match_viewer_fixture.py')
  const child = spawn(python, [script, directory], { cwd: backend, windowsHide: true })
  let logs = ''
  child.stderr.on('data', chunk => { logs += String(chunk) })
  const exited = new Promise<void>(done => child.once('close', () => done()))
  const ready = new Promise<Fixture>((done, reject) => {
    let buffer = ''
    child.stdout.on('data', chunk => {
      buffer += String(chunk)
      const newline = buffer.indexOf('\n')
      if (newline >= 0) {
        try { done(JSON.parse(buffer.slice(0, newline))) }
        catch { reject(new Error('Invalid fixture startup information')) }
      }
    })
    child.once('error', reject)
    child.once('exit', () => reject(new Error('Roster fixture exited: ' + logs)))
  })
  try {
    const fixture = await ready
    let healthy = false
    for (let attempt = 0; attempt < 80; attempt++) {
      try { if ((await fetch(fixture.origin + '/health')).ok) { healthy = true; break } }
      catch { /* Wait for the disposable EBS. */ }
      await new Promise(resolve => setTimeout(resolve, 50))
    }
    expect(healthy, logs).toBe(true)
    await exercise(fixture)
  } finally {
    cleanup()
    if (!child.stdin.destroyed) child.stdin.end('stop\n')
    const exitTimer = setTimeout(() => child.kill(), 3000)
    await exited
    clearTimeout(exitTimer)
    await rm(directory, { recursive: true, force: true })
  }
}

test('real EBS and ten independent desktop/mobile controllers follow roster lifecycle', async () => {
  await withFixture(async fixture => {
    const api = createRosterApi(fixture.origin)
    const channels = createChannelApi(fixture.origin)
    async function link(owner: AuthorizationContext, player: string) {
      const preview = await channels.preview(owner, player)
      expect(preview.cs2_eligible).toBe(true)
      if (!preview.cs2_eligible) throw new Error('Fixture profile should be eligible')
      await channels.confirm(owner, preview.profile.faceit_player_id, preview.preview_proof)
    }
    async function control(matchId: string, status: string, now: number, startedAt = 42) {
      const response = await fetch(fixture.origin + '/fixture/control', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ match_id: matchId, status, now, started_at: startedAt }),
      })
      expect(response.ok).toBe(true)
    }
    async function notify(matchId: string, event: string) {
      const response = await fetch(fixture.origin + '/api/v1/matches/faceit/webhook', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Faceit-Webhook-Token': fixture.webhookToken },
        body: JSON.stringify({ event, payload: { id: matchId, teams: [
          { roster: [{ id: 'p1-0' }, { id: 'p2-0' }] },
        ] } }),
      })
      expect(response.status).toBe(204)
    }
    const metrics = async () => fetch(fixture.origin + '/fixture/metrics').then(response => response.json()) as Promise<{ calls: number; completed: number }>

    await link(fixture.owner, 'p1-0')
    await link(fixture.other, 'p2-0')
    await expect(api.read({ ...fixture.viewer, channelId: fixture.other.channelId }, new AbortController().signal))
      .rejects.toMatchObject({ code: 'access_denied' })

    const sessions: Session[] = Array.from({ length: 10 }, (_, index) => {
      const surface: ViewerSurface = index % 2 === 0 ? 'desktop' : 'mobile'
      const host = { surface, visible: true, highlighted: false,
        authorization: index < 6 ? fixture.viewer : fixture.otherViewer }
      return { host, view: render(<SessionView api={api} host={host} />) }
    })
    const desktop = sessions[0]
    const mobile = sessions[1]
    const otherMobile = sessions[7]
    await waitFor(() => expect(within(mobile.view.container).getByText('No current match.')).toBeTruthy(), { timeout: 5000 })
    await control('m', 'READY', 1000)
    await notify('m', 'match_object_created')
    await waitFor(async () => expect((await metrics()).completed).toBeGreaterThanOrEqual(1), { timeout: 5000 })
    const eligibleStarted = performance.now()
    await control('m', 'ONGOING', 6000)
    const available = await Promise.all(sessions.map(async session => {
      await waitFor(() => expect(teamButton(session)).toBeTruthy(), { timeout: 10000 })
      return { surface: session.host.surface, ms: performance.now() - eligibleStarted }
    }))

    const interaction = { hover: [] as number[], exit: [] as number[], tap: [] as number[], dismiss: [] as number[] }
    const desktopWithin = within(desktop.view.container)
    const mobileWithin = within(mobile.view.container)
    const beforeInteractions = await metrics()
    for (let cycle = 0; cycle < 30; cycle++) {
      const team = cycle % 2 === 0 ? 1 : 2
      const trigger = teamButton(desktop, team)
      let started = performance.now()
      fireEvent.pointerEnter(trigger)
      expect(desktopWithin.getAllByRole('listitem')).toHaveLength(5)
      interaction.hover.push(performance.now() - started)
      started = performance.now()
      fireEvent.pointerLeave(trigger.parentElement!)
      expect(desktopWithin.queryByRole('list')).toBeNull()
      interaction.exit.push(performance.now() - started)

      started = performance.now()
      fireEvent.click(teamButton(mobile, team))
      expect(mobileWithin.getAllByRole('listitem')).toHaveLength(5)
      interaction.tap.push(performance.now() - started)
      started = performance.now()
      fireEvent.click(mobileWithin.getByRole('button', { name: 'Close team list' }))
      expect(mobileWithin.queryByRole('list')).toBeNull()
      interaction.dismiss.push(performance.now() - started)
    }
    expect((await metrics()).calls).toBe(beforeInteractions.calls)
    fireEvent.pointerEnter(teamButton(desktop, 1))
    expect(desktopWithin.getByText('Linked player')).toBeTruthy()
    expect(mobileWithin.queryByRole('list')).toBeNull()
    fireEvent.click(teamButton(mobile, 1))
    fireEvent.click(teamButton(mobile, 2))
    expect(mobileWithin.getAllByRole('listitem')).toHaveLength(5)
    expect(mobileWithin.queryByText('Linked player')).toBeNull()
    fireEvent.click(teamButton(otherMobile, 2))
    expect(within(otherMobile.view.container).getByText('Linked player')).toBeTruthy()

    await control('m', 'UNAVAILABLE', 21000)
    await waitFor(() => expect(mobileWithin.getByText(/Last confirmed roster is still available/)).toBeTruthy(), { timeout: 10000 })
    expect(mobileWithin.getByRole('list')).toBeTruthy()
    expect(desktopWithin.queryByText(/Last confirmed roster/)).toBeNull()
    desktop.host = { ...desktop.host, highlighted: true }
    desktop.view.rerender(<SessionView api={api} host={desktop.host} />)
    await waitFor(() => expect(desktopWithin.getByText(/Last confirmed roster/)).toBeTruthy(), { timeout: 10000 })

    await control('m', 'UNAVAILABLE', 81000)
    await waitFor(() => {
      expect(mobileWithin.queryByRole('list')).toBeNull()
      expect(desktopWithin.queryByRole('list')).toBeNull()
      expect(mobileWithin.getByText('FACEIT roster is temporarily unavailable.')).toBeTruthy()
      expect(desktopWithin.getByText('FACEIT roster is temporarily unavailable.')).toBeTruthy()
    }, { timeout: 10000 })
    await control('m', 'ONGOING', 111000)
    await waitFor(() => {
      expect(teamButton(mobile)).toBeTruthy()
      expect(teamButton(desktop)).toBeTruthy()
    }, { timeout: 10000 })
    expect(mobileWithin.queryByRole('list')).toBeNull()

    fireEvent.click(teamButton(mobile))
    fireEvent.pointerEnter(teamButton(desktop))
    const terminalStarted = performance.now()
    await notify('m', 'match_status_finished')
    const cleared = await Promise.all(sessions.map(async session => {
      await waitFor(() => expect(within(session.view.container).queryByRole('button')).toBeNull(), { timeout: 10000 })
      return { surface: session.host.surface, ms: performance.now() - terminalStarted }
    }))

    await control('next', 'ONGOING', 112000, 43)
    await notify('next', 'match_object_created')
    await waitFor(() => expect(teamButton(otherMobile)).toBeTruthy(), { timeout: 10000 })
    await waitFor(() => expect(teamButton(mobile)).toBeTruthy(), { timeout: 10000 })
    fireEvent.click(teamButton(mobile))
    await link(fixture.owner, 'unrelated')
    const linkStarted = performance.now()
    const linkCleared = await Promise.all(sessions.slice(0, 6).map(async session => {
      await waitFor(() => expect(within(session.view.container).queryByRole('button')).toBeNull(), { timeout: 10000 })
      return { surface: session.host.surface, ms: performance.now() - linkStarted }
    }))
    expect(teamButton(otherMobile)).toBeTruthy()
    fireEvent.click(teamButton(otherMobile))
    otherMobile.host = { ...otherMobile.host, visible: false }
    otherMobile.view.rerender(<SessionView api={api} host={otherMobile.host} />)
    expect(within(otherMobile.view.container).queryByRole('heading')).toBeNull()
    otherMobile.host = { ...otherMobile.host, visible: true }
    otherMobile.view.rerender(<SessionView api={api} host={otherMobile.host} />)
    await waitFor(() => expect(teamButton(otherMobile)).toBeTruthy(), { timeout: 5000 })
    expect(within(otherMobile.view.container).queryByRole('list')).toBeNull()
    const unlinked = await channels.unlink(fixture.other, 'p2-0')
    expect(unlinked.link).toBeNull()
    await waitFor(() => expect(within(otherMobile.view.container).getByText('No FACEIT profile linked.')).toBeTruthy(), { timeout: 10000 })

    for (const [name, samples] of Object.entries(interaction)) {
      const value = p95(samples)
      console.info(`UI ${name} n=${samples.length} p95=${value.toFixed(1)}ms max=${Math.max(...samples).toFixed(1)}ms`)
      expect(value).toBeLessThanOrEqual(500)
    }
    for (const [name, values] of Object.entries({ available, terminal: cleared, link: linkCleared })) {
      for (const surface of ['desktop', 'mobile']) {
        const samples = values.filter(value => value.surface === surface).map(value => value.ms)
        const value = p95(samples)
        console.info(`UI ${name} ${surface} n=${samples.length} p95=${value.toFixed(1)}ms max=${Math.max(...samples).toFixed(1)}ms`)
        expect(value).toBeLessThanOrEqual(10000)
      }
    }
  })
}, 90_000)

type ViewControl = { prefix?: string; label?: string; invalid?: 'nickname' | 'membership'; realtime?: boolean; block_completion?: boolean }
function fixtureDriver(fixture: Fixture) {
  const api = createRosterApi(fixture.origin)
  const channels = createChannelApi(fixture.origin)
  async function link(owner: AuthorizationContext, player: string) {
    const preview = await channels.preview(owner, player)
    if (!preview.cs2_eligible) throw new Error('Fixture profile should be eligible')
    return channels.confirm(owner, preview.profile.faceit_player_id, preview.preview_proof)
  }
  async function control(matchId: string, status: string, now: number, startedAt = 42, options: ViewControl = {}) {
    const response = await fetch(fixture.origin + '/fixture/control', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ match_id: matchId, status, now, started_at: startedAt, ...options }),
    })
    expect(response.ok).toBe(true)
  }
  async function notify(matchId: string, event: string, ids = ['p1-0', 'p2-0'], eventId?: string) {
    const response = await fetch(fixture.origin + '/api/v1/matches/faceit/webhook', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Faceit-Webhook-Token': fixture.webhookToken },
      body: JSON.stringify({ event, ...(eventId ? { event_id: eventId } : {}),
        payload: { id: matchId, teams: [{ roster: ids.map(id => ({ id })) }] } }),
    })
    expect(response.status).toBe(204)
  }
  async function metrics() {
    return await fetch(fixture.origin + '/fixture/metrics').then(response => response.json()) as {
      calls: number; completed: number; completion_failures: number; now: number; wall_ms: number; last_provider_wall_ms: number
    }
  }
  async function verified(action: () => Promise<unknown>) {
    const before = (await metrics()).completed
    await action()
    await waitFor(async () => expect((await metrics()).completed).toBeGreaterThan(before), { timeout: 10000 })
  }
  return { api, channels, link, control, notify, metrics, verified }
}

function mountViewer(api: RosterApi, authorization: AuthorizationContext, surface: ViewerSurface): Session {
  const host = { surface, visible: true, highlighted: true, authorization }
  return { host, view: render(<SessionView api={api} host={host} />) }
}

function updateViewer(session: Session, api: RosterApi, change: Partial<ViewerHostContext>) {
  session.host = { ...session.host, ...change }
  session.view.rerender(<SessionView api={api} host={session.host} />)
}

function openTeam(session: Session, team: 1 | 2 = 1) {
  const button = teamButton(session, team)
  if (session.host.surface === 'desktop') {
    fireEvent.pointerLeave(button.parentElement!)
    fireEvent.pointerEnter(button, { clientX: team * 20, clientY: 50 })
  } else fireEvent.click(button)
}

function closeTeam(session: Session, team: 1 | 2 = 1) {
  if (session.host.surface === 'desktop') fireEvent.pointerLeave(teamButton(session, team).parentElement!)
  else fireEvent.click(within(session.view.container).getByRole('button', { name: 'Close team list' }))
}

async function visibleChoices(sessions: Session[], expected: boolean) {
  await Promise.all(sessions.map(session => waitFor(() => {
    const buttons = within(session.view.container).queryAllByRole('button').filter(button => button.hasAttribute('aria-expanded'))
    expect(buttons).toHaveLength(expected ? 2 : 0)
    if (!expected) expect(within(session.view.container).queryByRole('list')).toBeNull()
  }, { timeout: 10000 })))
}

function collapsed(sessions: Session[]) {
  for (const session of sessions) {
    expect(within(session.view.container).queryByRole('list')).toBeNull()
    expect(teamButton(session).getAttribute('aria-expanded')).toBe('false')
    expect(teamButton(session, 2).getAttribute('aria-expanded')).toBe('false')
  }
}

function assertTeam(session: Session, team: 1 | 2, label: string, linked: boolean) {
  const scope = within(session.view.container)
  const items = scope.getAllByRole('listitem')
  expect(items.map(item => item.textContent?.replace('Linked player', ''))).toEqual(
    Array.from({ length: 5 }, (_, index) => label + 'Nick ' + team + '-' + index))
  expect(Boolean(scope.queryByText('Linked player'))).toBe(linked)
}

const bothSurfaces: ViewerSurface[] = ['desktop', 'mobile']

test('real EBS through both surfaces covers incomplete exhaustion, active invalidation, newer selection and reconciliation', async () => {
  await withFixture(async fixture => {
    const d = fixtureDriver(fixture)
    await d.link(fixture.owner, 'p1-0')
    await d.link(fixture.other, 'p2-0')
    await d.link(fixture.nonparticipant, 'unrelated')
    const primary = bothSurfaces.map(surface => mountViewer(d.api, fixture.viewer, surface))
    const secondary = bothSurfaces.map(surface => mountViewer(d.api, fixture.otherViewer, surface))
    const outsider = bothSurfaces.map(surface => mountViewer(d.api, fixture.nonparticipantViewer, surface))
    const viewers = [...primary, ...secondary]
    let now = 1000
    await d.verified(async () => {
      await d.control('m', 'READY', now)
      await d.notify('m', 'match_object_created')
    })
    await waitFor(() => expect(within(primary[1].view.container).getByText('Waiting for gameplay.')).toBeTruthy(), { timeout: 10000 })
    await visibleChoices([...viewers, ...outsider], false)
    expect(within(primary[0].view.container).queryByRole('alert')).toBeNull()
    for (const elapsed of [5000, 5000, 10000, 20000]) {
      now += elapsed
      await d.verified(() => d.control('m', 'ONGOING', now, 42, { invalid: 'nickname' }))
    }
    await Promise.all(viewers.map(session => waitFor(() =>
      expect(within(session.view.container).getByText('FACEIT roster is temporarily unavailable.')).toBeTruthy(),
      { timeout: 10000 })))
    await visibleChoices(viewers, false)

    now++
    await d.verified(async () => {
      await d.control('m', 'ONGOING', now)
      await d.notify('m', 'match_status_ready')
    })
    await visibleChoices(viewers, true)
    collapsed(viewers)
    const fresh = bothSurfaces.map(surface => mountViewer(d.api, fixture.viewer, surface))
    await visibleChoices(fresh, true)
    collapsed(fresh)
    fresh.forEach(session => session.view.unmount())
    openTeam(primary[0]); openTeam(primary[1])
    assertTeam(primary[0], 1, '', true); assertTeam(primary[1], 1, '', true)

    // A real scoped-denial response must close an already opened view, and fresh auth restores it.
    for (const session of primary) updateViewer(session, d.api,
      { authorization: { ...fixture.viewer, channelId: fixture.other.channelId } })
    await Promise.all(primary.map(session => waitFor(() =>
      expect(within(session.view.container).getByText('Roster access denied for this channel.')).toBeTruthy(),
      { timeout: 10000 })))
    await visibleChoices(primary, false)
    await expect(d.channels.preview(fixture.viewer, 'unrelated')).rejects.toMatchObject({ code: 'channel_links.access_denied' })
    expect((await d.channels.read(fixture.owner)).link?.faceit_player_id).toBe('p1-0')
    for (const session of primary) updateViewer(session, d.api, { authorization: fixture.viewer })
    await visibleChoices(primary, true)
    collapsed(primary)

    // Previously active preparation and trusted invalidity clear lists before any grace deadline.
    for (const session of viewers) openTeam(session)
    now += 15000
    await d.verified(() => d.control('m', 'READY', now))
    await visibleChoices(viewers, false)
    now += 15000
    await d.verified(() => d.control('m', 'ONGOING', now))
    await visibleChoices(viewers, true)
    collapsed(viewers)
    for (const session of viewers) openTeam(session)
    now += 15000
    await d.verified(() => d.control('m', 'UNAVAILABLE', now))
    await Promise.all(viewers.map(session => waitFor(() =>
      expect(within(session.view.container).getByText(/Last confirmed roster is still available/)).toBeTruthy(),
      { timeout: 10000 })))
    now += 5000
    await d.verified(() => d.control('m', 'ONGOING', now, 42, { invalid: 'nickname' }))
    await visibleChoices(viewers, false)
    now += 10000
    await d.verified(() => d.control('m', 'ONGOING', now))
    await visibleChoices(viewers, true)
    collapsed(viewers)

    // Stalled actual HTTP responses become obsolete after the independent three-second deadline.
    let stall = false
    const held: (() => void)[] = []
    const stalledApi = createRosterApi(fixture.origin, async (...args) => {
      const response = await fetch(...args)
      if (stall) await new Promise<void>(resolve => { held.push(resolve) })
      return response
    })
    const stalled = bothSurfaces.map(surface => mountViewer(stalledApi, fixture.viewer, surface))
    await visibleChoices(stalled, true)
    stalled.forEach(session => openTeam(session))
    stall = true
    await waitFor(() => expect(held.length).toBeGreaterThanOrEqual(2), { timeout: 10000 })
    await Promise.all(stalled.map(session => waitFor(() =>
      expect(within(session.view.container).getByText('Roster is temporarily unavailable.')).toBeTruthy(),
      { timeout: 10000 })))
    await visibleChoices(stalled, false)
    stall = false
    held.splice(0).forEach(resolve => resolve())
    await visibleChoices(stalled, true)
    collapsed(stalled)
    stalled.forEach(session => session.view.unmount())

    // Active -> newer, before old terminal, closes all previous lists. Late and terminal events cannot clear the new one.
    for (const session of viewers) openTeam(session)
    now++
    await d.verified(async () => {
      await d.control('newer', 'ONGOING', now, 43, { label: 'New ' })
      await d.notify('newer', 'match_object_created')
    })
    await waitFor(() => collapsed(viewers), { timeout: 10000 })
    for (const session of viewers) {
      openTeam(session, 2)
      assertTeam(session, 2, 'New ', secondary.includes(session))
    }
    await d.notify('m', 'match_status_ready', ['p1-0', 'p2-0'], 'old-duplicate')
    await d.notify('m', 'match_status_finished')
    await new Promise(resolve => setTimeout(resolve, 3100))
    for (const session of viewers) assertTeam(session, 2, 'New ', secondary.includes(session))

    // Preview without confirm cancels a proposed replacement. Lose only the response of a real committed replacement.
    await d.channels.preview(fixture.owner, 'unrelated')
    expect((await d.channels.read(fixture.owner)).link?.faceit_player_id).toBe('p1-0')
    const ambiguous = createChannelApi(fixture.origin, async (input, options) => {
      const response = await fetch(input, options)
      if (options?.method === 'PUT') throw new Error('fixture lost the response')
      return response
    })
    const selection = await ambiguous.preview(fixture.owner, 'p2-0')
    if (!selection.cs2_eligible) throw new Error('Fixture replacement invalid')
    await expect(ambiguous.confirm(fixture.owner, 'p2-0', selection.preview_proof))
      .rejects.toMatchObject({ unknown: true })
    expect((await ambiguous.read(fixture.owner)).link?.faceit_player_id).toBe('p2-0')
    await waitFor(() => collapsed(primary), { timeout: 10000 })
    for (const session of primary) { openTeam(session, 2); assertTeam(session, 2, 'New ', true) }
    for (const session of secondary) assertTeam(session, 2, 'New ', true)
    await visibleChoices(outsider, false)

    await d.notify('newer', 'match_status_finished')
    await visibleChoices(viewers, false)
    const afterTerminal = bothSurfaces.map(surface => mountViewer(d.api, fixture.viewer, surface))
    await waitFor(() => expect(within(afterTerminal[1].view.container).getByText('No current match.')).toBeTruthy(), { timeout: 10000 })
    await visibleChoices(afterTerminal, false)
  })
}, 150_000)
test('both viewer surfaces expire unpublished grace and hide authoritative invalidation', async () => {
  await withFixture(async fixture => {
    const d = fixtureDriver(fixture)
    await d.link(fixture.owner, 'p1-0')
    const viewers = bothSurfaces.map(surface => mountViewer(d.api, fixture.viewer, surface))
    await d.verified(async () => {
      await d.control('m', 'ONGOING', 1000)
      await d.notify('m', 'match_object_created')
    })
    await visibleChoices(viewers, true)
    viewers.forEach(session => openTeam(session))
    await d.control('m', 'UNAVAILABLE', 16000, 42, { block_completion: true })
    await waitFor(async () => expect((await d.metrics()).completion_failures).toBeGreaterThan(1), { timeout: 10000 })
    await Promise.all(viewers.map(session => waitFor(() => {
      expect(within(session.view.container).getByText(/Last confirmed roster is still available/)).toBeTruthy()
      expect(within(session.view.container).getByRole('list')).toBeTruthy()
    }, { timeout: 10000 })))
    await d.control('m', 'UNAVAILABLE', 76000, 42, { block_completion: true })
    await visibleChoices(viewers, false)
    const joining = bothSurfaces.map(surface => mountViewer(d.api, fixture.viewer, surface))
    await Promise.all(joining.map(session => waitFor(() =>
      expect(within(session.view.container).getByText('FACEIT roster is temporarily unavailable.')).toBeTruthy(),
      { timeout: 10000 })))
    await visibleChoices(joining, false)

    await d.verified(() => d.control('m', 'ONGOING', 76001, 42, { block_completion: false }))
    await visibleChoices([...viewers, ...joining], true)
    collapsed([...viewers, ...joining])
    viewers.forEach(session => openTeam(session))
    const failures = (await d.metrics()).completion_failures
    await d.control('m', 'ONGOING', 91001, 42, { invalid: 'nickname', block_completion: true })
    await waitFor(async () => expect((await d.metrics()).completion_failures).toBeGreaterThan(failures), { timeout: 10000 })
    await visibleChoices([...viewers, ...joining], false)
    await d.notify('m', 'match_status_finished')
    await d.control('m', 'FINISHED', 91002, 42, { block_completion: false })
    await visibleChoices([...viewers, ...joining], false)
  })
}, 60_000)

const fullTiming = process.env.MATCH_FULL_UI_TIMING === '1'
const sleep = (ms: number) => new Promise<void>(resolve => setTimeout(resolve, Math.max(0, ms)))
type Timing = { surface: ViewerSurface; ms: number }[]
function reportTiming(name: string, values: Timing, threshold: number) {
  for (const surface of bothSurfaces) {
    const samples = values.filter(value => value.surface === surface).map(value => value.ms).sort((a, b) => a - b)
    expect(samples.length).toBeGreaterThan(0)
    const value = p95(samples)
    console.info(name, surface, 'n=' + samples.length, 'p50=' + samples[Math.floor(samples.length / 2)].toFixed(1),
      'p95=' + value.toFixed(1), 'max=' + Math.max(...samples).toFixed(1), 'ms')
    expect(value).toBeLessThanOrEqual(threshold)
  }
}

async function collectTransition(sessions: Session[], started: number, predicate: (session: Session) => void): Promise<Timing> {
  return Promise.all(sessions.map(async session => {
    await waitFor(() => predicate(session), { timeout: 10000 })
    return { surface: session.host.surface, ms: performance.now() - started }
  }))
}

function assertChoices(session: Session, present: boolean) {
  const scope = within(session.view.container)
  expect(scope.queryAllByRole('button').filter(button => button.hasAttribute('aria-expanded'))).toHaveLength(present ? 2 : 0)
  expect(scope.queryByRole('list')).toBeNull()
}

test.skipIf(!fullTiming)('paced lifecycle NF-01 NF-03 NF-08 twenty transitions across ten minutes', async () => {
  await withFixture(async fixture => {
    const d = fixtureDriver(fixture)
    const owners = [fixture.owner, fixture.other]
    const auth = [fixture.viewer, fixture.otherViewer]
    const prefixes = ['a-', 'b-']
    const linked = [1, 1] as (1 | 2)[]
    let readCount = 0
    let readErrors = 0
    const api: RosterApi = { async read(context, signal) {
      readCount++
      try { return await d.api.read(context, signal) }
      catch (error) { readErrors++; throw error }
    } }
    await Promise.all(owners.map((owner, index) => d.link(owner, prefixes[index] + 'p1-0')))
    const sessions = Array.from({ length: 10 }, (_, index) =>
      mountViewer(api, auth[Math.floor(index / 5)], bothSurfaces[index % 2]))
    await d.link(fixture.nonparticipant, 'outside')
    const observers = bothSurfaces.map(surface => mountViewer(d.api, fixture.nonparticipantViewer, surface))
    const available: Timing = [], terminal: Timing = [], changed: Timing = []
    const start = performance.now()
    let now = 1000
    const verifiedDelay: number[] = []
    for (let cycle = 0; cycle < 20; cycle++) {
      const group = cycle % 2
      const prefix = prefixes[group], match = 'paced-' + cycle, label = match + ' '
      const current = sessions.slice(group * 5, group * 5 + 5)
      const other = sessions.filter(session => !current.includes(session))
      now += 1000
      await d.verified(async () => {
        await d.control(match, 'READY', now, cycle + 100, { prefix, label })
        await d.notify(match, 'match_object_created', [prefix + 'p1-0', prefix + 'p2-0'])
      })
      await visibleChoices(current, false)
      now += 5000
      const initial = performance.now(), initialWall = Date.now()
      await d.verified(() => d.control(match, 'ONGOING', now, cycle + 100, { prefix, label }))
      verifiedDelay.push((await d.metrics()).last_provider_wall_ms - initialWall)
      available.push(...await collectTransition(current, initial, session => assertChoices(session, true)))
      await visibleChoices([...other, ...observers], false)
      for (const session of current) {
        for (const team of [1, 2] as const) {
          openTeam(session, team)
          assertTeam(session, team, label, linked[group] === team)
          closeTeam(session, team)
        }
        openTeam(session, linked[group])
      }

      if (cycle === 0) {
        await d.link(fixture.nonparticipant, prefix + 'p1-0')
        await visibleChoices(observers, true)
        for (const session of observers) { openTeam(session); assertTeam(session, 1, label, true); closeTeam(session) }
        await d.link(fixture.nonparticipant, 'outside')
        await visibleChoices(observers, false)
      }

      const measured = performance.now()
      const oldPlayer = prefix + 'p' + linked[group] + '-0'
      if (cycle % 4 < 2) {
        linked[group] = linked[group] === 1 ? 2 : 1
        await d.link(owners[group], prefix + 'p' + linked[group] + '-0')
        changed.push(...await collectTransition(current, measured, session => assertChoices(session, true)))
      } else {
        if (cycle % 4 === 2) await d.channels.unlink(owners[group], oldPlayer)
        else await d.link(owners[group], 'outside-' + cycle)
        changed.push(...await collectTransition(current, measured, session => assertChoices(session, false)))
        await d.link(owners[group], oldPlayer)
        await visibleChoices(current, true)
      }
      collapsed(current)
      for (const session of current) {
        openTeam(session, linked[group])
        assertTeam(session, linked[group], label, true)
      }
      now++
      await d.control(match, 'UNAVAILABLE', now, cycle + 100, { prefix, label })
      const endedAt = performance.now()
      await d.notify(match, 'match_status_finished')
      terminal.push(...await collectTransition(current, endedAt, session => assertChoices(session, false)))
      await d.notify(match, 'match_status_ready', [prefix + 'p1-0'], 'late-' + cycle)
      await visibleChoices(sessions, false)
      console.info('paced transition', cycle + 1, 'of 20')
      await sleep(start + (cycle + 1) * 30000 - performance.now())
    }
    expect(readErrors).toBe(0)
    reportTiming('NF-01 eligible', available, 10000)
    reportTiming('NF-03 terminal', terminal, 10000)
    reportTiming('NF-03 effective link', changed, 10000)
    expect(verifiedDelay).toHaveLength(20)
    console.info('NF-01 provider confirmation n=20 p95=' + p95(verifiedDelay).toFixed(1) + 'ms',
      'reads=' + readCount, 'elapsed=' + ((performance.now() - start) / 1000).toFixed(1) + 's', 'errors=' + readErrors)
  })
}, 700_000)

test.skipIf(!fullTiming)('paced interactive NF-02 NF-07 three-minute ten-viewer cohort', async () => {
  await withFixture(async fixture => {
    const d = fixtureDriver(fixture)
    await d.link(fixture.owner, 'p1-0')
    await d.link(fixture.other, 'p2-0')
    let reads = 0, errors = 0
    const durations: number[] = []
    const api: RosterApi = { async read(context, signal) {
      const started = performance.now()
      try { return await d.api.read(context, signal) }
      catch (error) { if (!signal.aborted) errors++; throw error }
      finally { if (!signal.aborted) { reads++; durations.push(performance.now() - started) } }
    } }
    const viewers = Array.from({ length: 10 }, (_, i) => mountViewer(api,
      i < 6 ? fixture.viewer : fixture.otherViewer, bothSurfaces[i % 2]))
    await d.verified(async () => {
      await d.control('interactive', 'ONGOING', 1000, 100)
      await d.notify('interactive', 'match_object_created')
    })
    await visibleChoices(viewers, true)
    const before = await d.metrics()
    const measured = { hover: [] as number[], exit: [] as number[], tap: [] as number[], dismiss: [] as number[] }
    const start = performance.now()
    for (let cycle = 0; cycle < 30; cycle++) {
      const desktop = viewers[(2 * (cycle % 5))]
      const mobile = viewers[(2 * (cycle % 5)) + 1]
      const another = viewers[(2 * ((cycle + 1) % 5)) + 1]
      const team = (cycle % 2 + 1) as 1 | 2
      for (const [session, reveal, dismiss] of [[desktop, 'hover', 'exit'], [mobile, 'tap', 'dismiss']] as const) {
        let t = performance.now()
        openTeam(session, team)
        assertTeam(session, team, '', session.host.authorization?.channelId === fixture.viewer.channelId ? team === 1 : team === 2)
        measured[reveal].push(performance.now() - t)
        expect(within(another.view.container).queryByRole('list')).toBeNull()
        if (session.host.surface === 'desktop') fireEvent.pointerEnter(within(session.view.container).getByRole('list'))
        else if (cycle % 3 === 0) { fireEvent.click(teamButton(session, team === 1 ? 2 : 1)); expect(within(session.view.container).getAllByRole('listitem')).toHaveLength(5) }
        t = performance.now()
        if (session.host.surface === 'mobile' && cycle % 3 === 1) fireEvent.click(teamButton(session, team))
        else closeTeam(session, team)
        expect(within(session.view.container).queryByRole('list')).toBeNull()
        measured[dismiss].push(performance.now() - t)
      }
      if (cycle % 5 === 0) {
        updateViewer(another, api, { visible: false })
        expect(within(another.view.container).queryByRole('button')).toBeNull()
        updateViewer(another, api, { visible: true })
        await visibleChoices([another], true)
      }
      await sleep(start + (cycle + 1) * 4000 - performance.now())
    }
    await sleep(start + 180000 - performance.now())
    const after = await d.metrics()
    expect(after.calls).toBe(before.calls)
    expect(errors).toBe(0)
    for (const [kind, values] of Object.entries(measured)) {
      expect(values).toHaveLength(30)
      console.info('NF-02', kind, 'n=30 p95=' + p95(values).toFixed(1) + 'ms max=' + Math.max(...values).toFixed(1) + 'ms')
      expect(p95(values)).toBeLessThanOrEqual(500)
    }
    expect(reads).toBeGreaterThanOrEqual(590)
    console.info('NF-07 reads=' + reads, 'p95=' + p95(durations).toFixed(1) + 'ms',
      'max=' + Math.max(...durations).toFixed(1) + 'ms', 'errors=' + errors, 'provider_amplification=' + (after.calls - before.calls))
    expect(p95(durations)).toBeLessThanOrEqual(500)
  })
}, 240_000)

test.skipIf(!fullTiming)('paced freshness NF-06 four real ninety-second outage cohorts', async () => {
  await withFixture(async fixture => {
    const d = fixtureDriver(fixture)
    await d.link(fixture.owner, 'p1-0')
    await d.link(fixture.other, 'p2-0')
    const held: (() => void)[] = []
    let stall = false
    const stalledApi = createRosterApi(fixture.origin, async (...args) => {
      const response = await fetch(...args)
      if (stall) await new Promise<void>(resolve => held.push(resolve))
      return response
    })
    const viewers = Array.from({ length: 10 }, (_, i) => mountViewer(i === 0 ? stalledApi : d.api,
      i < 6 ? fixture.viewer : fixture.otherViewer, bothSurfaces[i % 2]))
    let now = 1000
    for (let index = 0; index < 4; index++) {
      const match = 'outage-' + index
      const start = 150 + index
      await d.verified(async () => {
        await d.control(match, 'ONGOING', now, start)
        await d.notify(match, 'match_object_created')
      })
      await visibleChoices(viewers, true)
      for (const session of viewers) openTeam(session)
      now += 15000
      await d.verified(() => d.control(match, 'UNAVAILABLE', now, start, { realtime: true }))
      const snapshot = await d.api.read(fixture.viewer, new AbortController().signal)
      if (snapshot.state !== 'temporarily_unavailable' || !snapshot.roster) throw new Error('Expected provider grace')
      const observedClock = await d.metrics()
      const failure = observedClock.wall_ms - (observedClock.now - snapshot.grace_started_at_ms)
      console.info('NF-06 cohort', index, 'provider-to-observation delta=' + (failure - observedClock.last_provider_wall_ms) + 'ms')
      await Promise.all(viewers.map(session => waitFor(() =>
        expect(within(session.view.container).getByText(/Last confirmed roster is still available/)).toBeTruthy(),
        { timeout: 10000 })))
      const removals = viewers.map(session => new Promise<number>(resolve => {
        const observer = new MutationObserver(() => {
          const controls = within(session.view.container).queryAllByRole('button').filter(button => button.hasAttribute('aria-expanded'))
          if (!controls.length) { observer.disconnect(); resolve(Date.now() - failure) }
        })
        observer.observe(session.view.container, { childList: true, subtree: true })
        setTimeout(() => { observer.disconnect(); resolve(Infinity) }, 90000)
      }))
      if (index === 0) {
        stall = true
        await visibleChoices([viewers[0]], false)
        stall = false; held.splice(0).forEach(resolve => resolve())
      }
      if (index === 1) {
        await sleep(failure + 20000 - Date.now())
        await d.control(match, 'ONGOING', (await d.metrics()).now, start, { realtime: true })
        await Promise.all(viewers.map(session => waitFor(() => {
          expect(within(session.view.container).queryByText(/Last confirmed roster/)).toBeNull()
          expect(teamButton(session)).toBeTruthy()
        }, { timeout: 25000 })))
      } else if (index === 3) {
        await sleep(failure + 20000 - Date.now())
        await d.notify(match, 'match_status_finished')
        await visibleChoices(viewers, false)
        const elapsed = await Promise.all(removals)
        expect(Math.max(...elapsed)).toBeLessThanOrEqual(60000)
        console.info('NF-06 terminal early clear max=' + Math.max(...elapsed) + 'ms')
      } else {
        await sleep(failure + 58000 - Date.now())
        await visibleChoices(viewers, false)
        const elapsed = await Promise.all(removals)
        console.info('NF-06 exact expiry cohort ' + index + ' removals=' + elapsed.join(',') + 'ms')
        expect(Math.max(...elapsed)).toBeLessThanOrEqual(60000)
        if (index === 2) {
          await sleep(failure + 62000 - Date.now())
          await d.control(match, 'ONGOING', (await d.metrics()).now, start, { realtime: true })
          await visibleChoices(viewers, true)
          collapsed(viewers)
        }
      }
      await sleep(failure + 90000 - Date.now())
      if (index === 1) await visibleChoices(viewers, true)
      if (index !== 3) await d.notify(match, 'match_status_finished')
      await visibleChoices(viewers, false)
      now = (await d.metrics()).now + 1
      console.info('NF-06 completed cohort', index + 1, 'of 4')
    }
  })
}, 460_000)
