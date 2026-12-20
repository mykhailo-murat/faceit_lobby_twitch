// @vitest-environment jsdom
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { createChannelApi } from './api'
import { ChannelConfiguration } from './ChannelConfiguration'
import type { AuthorizationContext } from './twitchAuthorization'

type Fixture = {
  origin: string
  owner: AuthorizationContext
  other: AuthorizationContext
  viewer: AuthorizationContext
}

test('real configuration journey through the typed client, signed authorization, EBS and SQLite', async () => {
  const backend = resolve(process.cwd(), existsSync(resolve(process.cwd(), 'backend')) ? 'backend' : '../backend')
  const pythonPath = join(backend, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  const python = process.env.FACEIT_TEST_PYTHON ?? (existsSync(pythonPath) ? pythonPath : 'python')
  const directory = await mkdtemp(join(tmpdir(), 'faceit-ui-'))
  const child = spawn(python, [join(backend, 'tests/channel_ui_fixture.py'), directory], {
    cwd: backend, windowsHide: true,
  })
  let logs = ''
  child.stderr.on('data', chunk => { logs += String(chunk) })
  const exited = new Promise<void>(resolve => child.once('close', () => resolve()))
  const ready = new Promise<Fixture>((resolve, reject) => {
    let buffer = ''
    child.stdout.on('data', chunk => {
      buffer += String(chunk)
      const newline = buffer.indexOf('\n')
      if (newline >= 0) {
        try { resolve(JSON.parse(buffer.slice(0, newline))) }
        catch { reject(new Error('Invalid fixture startup information')) }
      }
    })
    child.once('error', reject)
    child.once('exit', () => reject(new Error('Fixture exited: ' + logs)))
  })
  try {
    const fixture = await ready
    let health = false
    for (let attempt = 0; attempt < 50; attempt++) {
      try { if ((await fetch(fixture.origin + '/health')).ok) { health = true; break } }
      catch { /* Wait until the local EBS starts. */ }
      await new Promise(resolve => setTimeout(resolve, 50))
    }
    expect(health, logs).toBe(true)
    let lostResponse = false
    let removals = 0
    const api = createChannelApi(fixture.origin, async (input, options) => {
      const response = await fetch(input, options)
      if (options?.method === 'DELETE') {
        removals++
        if (lostResponse) {
          lostResponse = false
          await response.text()
          throw new TypeError('fixture response lost after committed deletion')
        }
      }
      return response
    })

    let view = render(<ChannelConfiguration api={api} authorization={fixture.owner} />)
    expect(await screen.findByText(/No FACEIT profile linked/i)).toBeTruthy()

    async function search(name: string) {
      fireEvent.change(screen.getByLabelText('FACEIT nickname'), { target: { value: name } })
      fireEvent.click(screen.getByRole('button', { name: 'Search' }))
      return screen.findByText(name)
    }

    await search('Ineligible')
    expect((screen.getByRole('button', { name: 'Confirm profile' }) as HTMLButtonElement).disabled).toBe(true)
    await search('Enrolled')
    fireEvent.click(screen.getByRole('button', { name: 'Confirm profile' }))
    expect(await screen.findByText('Profile saved.')).toBeTruthy()
    const prerequisite = 'Live match tracking during testing requires manual enrollment.'
    expect(screen.getByText(prerequisite)).toBeTruthy()

    const otherPreview = await api.preview(fixture.other, 'Enrolled')
    if (!otherPreview.cs2_eligible) throw new Error('Expected eligible fixture')
    await api.confirm(fixture.other, 'Enrolled', otherPreview.preview_proof)

    view.unmount()
    view = render(<ChannelConfiguration api={api} authorization={fixture.owner} />)
    expect(await screen.findByText('Enrolled')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Change profile' }))
    await search('OutsideSubscription')
    fireEvent.click(screen.getByRole('button', { name: 'Confirm profile' }))
    expect(await screen.findByText('Profile saved.')).toBeTruthy()
    expect(screen.getByText(prerequisite)).toBeTruthy()
    expect((await api.read(fixture.owner)).link?.faceit_player_id).toBe('OutsideSubscription')

    fireEvent.click(screen.getByRole('button', { name: 'Unlink' }))
    const alternate = await api.preview(fixture.owner, 'Newer')
    if (!alternate.cs2_eligible) throw new Error('Expected eligible fixture')
    await api.confirm(fixture.owner, 'Newer', alternate.preview_proof)
    fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
    expect(await screen.findByText(/The linked profile has changed/i)).toBeTruthy()
    expect(screen.getByText('Newer')).toBeTruthy()

    fireEvent.click(screen.getByRole('button', { name: 'Unlink' }))
    lostResponse = true
    fireEvent.click(screen.getByRole('button', { name: 'Unlink profile' }))
    expect(await screen.findByText(/No FACEIT profile linked/i)).toBeTruthy()
    expect(screen.getByText(/The previous operation result is unknown/i)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Check again' }))
    expect(await screen.findByText(/No FACEIT profile linked/i)).toBeTruthy()
    expect(removals).toBe(2)
    expect((await api.read(fixture.other)).link?.faceit_player_id).toBe('Enrolled')

    view.rerender(<ChannelConfiguration api={api} authorization={fixture.viewer} />)
    expect(screen.getByText(/Configuration access denied/i)).toBeTruthy()
    expect(screen.queryByLabelText('FACEIT nickname')).toBeNull()
    await expect(api.read(fixture.viewer)).rejects.toMatchObject({ code: 'channel_links.access_denied' })
    await expect(api.read({ ...fixture.other, channelId: fixture.owner.channelId }))
      .rejects.toMatchObject({ code: 'channel_links.access_denied' })
  } finally {
    cleanup()
    if (!child.stdin.destroyed) child.stdin.end('stop\n')
    const exitTimer = setTimeout(() => child.kill(), 3000)
    await exited
    clearTimeout(exitTimer)
    await rm(directory, { recursive: true, force: true })
  }
}, 30_000)
