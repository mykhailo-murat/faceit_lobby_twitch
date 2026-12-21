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

test('real EBS and ten independent desktop/mobile controllers follow roster lifecycle', async () => {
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
    expect(desktopWithin.getByText(/Last confirmed roster/)).toBeTruthy()

    await control('m', 'UNAVAILABLE', 81000)
    await waitFor(() => expect(mobileWithin.queryByRole('list')).toBeNull(), { timeout: 10000 })
    expect(mobileWithin.getByText('FACEIT roster is temporarily unavailable.')).toBeTruthy()
    await control('m', 'ONGOING', 111000)
    await waitFor(() => expect(teamButton(mobile)).toBeTruthy(), { timeout: 10000 })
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
  } finally {
    cleanup()
    if (!child.stdin.destroyed) child.stdin.end('stop\n')
    const exitTimer = setTimeout(() => child.kill(), 3000)
    await exited
    clearTimeout(exitTimer)
    await rm(directory, { recursive: true, force: true })
  }
}, 90_000)
