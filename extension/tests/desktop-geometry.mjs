import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, readFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createServer } from 'vite'

const chrome = [process.env.CHROME_PATH,
  process.platform === 'win32' && join(process.env.ProgramFiles ?? '', 'Google/Chrome/Application/chrome.exe'),
  process.platform === 'win32' && join(process.env['ProgramFiles(x86)'] ?? '', 'Microsoft/Edge/Application/msedge.exe'),
  '/usr/bin/chromium', '/usr/bin/google-chrome',
].find(path => path && existsSync(path))
assert.ok(chrome, 'Set CHROME_PATH to an installed Chromium browser')
const delay = ms => new Promise(resolve => setTimeout(resolve, ms))
async function until(check, message) {
  for (let attempt = 0; attempt < 100; attempt++) {
    const result = await check()
    if (result) return result
    await delay(100)
  }
  throw new Error(message)
}

const roster = {
  state: 'available', grace_remaining_ms: null,
  roster: { faceit_match_id: 'geometry', linked_faceit_player_id: 'p1-0',
    teams: [1, 2].map(team => ({
      team_position: team, team_name: 'Team ' + team,
      players: Array.from({ length: 5 }, (_, i) => ({
        faceit_player_id: 'p' + team + '-' + i, nickname: 'Long fixture nickname ' + i,
      })),
    })),
  },
}
const auth = 'fixture.' + Buffer.from(JSON.stringify({ role: 'viewer', channel_id: 'geometry' })).toString('base64url') + '.signature'
const helper = `<script>
window.Twitch = { ext: { onAuthorized(callback) {
  queueMicrotask(() => callback({ channelId: 'geometry', token: ${JSON.stringify(auth)} }))
} } };
const originalFetch = window.fetch;
window.fetch = (input, options) => String(input).includes('/match-roster')
  ? Promise.resolve(Response.json(${JSON.stringify(roster)}))
  : originalFetch(input, options);
</script>`
const server = await createServer({
  root: fileURLToPath(new URL('..', import.meta.url)),
  server: { host: '127.0.0.1', port: 0 },
  plugins: [{
    name: 'geometry-test-host',
    transformIndexHtml(html) {
      return html.replace(/<script src="https:\/\/extension-files\.twitch\.tv\/helper\/v1\/twitch-ext\.min\.js"><\/script>/, helper)
        .replace('<div id="root">', '<div id="underlying" style="position:fixed;inset:0"></div><div id="root">')
    },
  }],
})
const directory = await mkdtemp(join(tmpdir(), 'faceit-chromium-'))
let child
let socket
try {
  await server.listen()
  const origin = 'http://127.0.0.1:' + server.httpServer.address().port
  child = spawn(chrome, ['--headless=new', '--no-first-run', '--no-default-browser-check',
    '--disable-background-networking', '--remote-debugging-port=0', '--user-data-dir=' + directory, 'about:blank'],
    { windowsHide: true, stdio: 'ignore' })
  const exited = new Promise(resolve => child.once('exit', resolve))
  const port = await until(async () => {
    try { return (await readFile(join(directory, 'DevToolsActivePort'), 'utf8')).split('\n')[0] }
    catch { return false }
  }, 'Chromium did not expose its temporary debugging endpoint')
  const target = await until(async () => {
    try {
      const pages = await (await fetch('http://127.0.0.1:' + port + '/json/list')).json()
      return pages.find(page => page.type === 'page')
    } catch { return false }
  }, 'Chromium page unavailable')
  socket = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve, { once: true })
    socket.addEventListener('error', reject, { once: true })
  })
  let sequence = 0
  const pending = new Map()
  socket.addEventListener('message', event => {
    const reply = JSON.parse(event.data)
    const request = pending.get(reply.id)
    if (!request) return
    pending.delete(reply.id)
    if (reply.error) request.reject(new Error(JSON.stringify(reply.error)))
    else request.resolve(reply.result)
  })
  const send = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++sequence
    pending.set(id, { resolve, reject })
    socket.send(JSON.stringify({ id, method, params }))
  })
  async function evaluate(expression) {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true })
    if (result.exceptionDetails) throw new Error(JSON.stringify(result.exceptionDetails))
    return result.result.value
  }
  const size = (width, height = 600) => send('Emulation.setDeviceMetricsOverride',
    { width, height, deviceScaleFactor: 1, mobile: false })
  const move = (x, y) => send('Input.dispatchMouseEvent', { type: 'mouseMoved', x, y })
  const trigger = team => `document.querySelector('[aria-label="Show Team ${team} roster"]')`
  const expanded = team => evaluate(`${trigger(team)}?.getAttribute('aria-expanded') === 'true'`)
  function panelRect(team) {
    return evaluate(`(() => {
      const button = ${trigger(team)};
      const panel = document.getElementById(button.getAttribute('aria-controls'))?.parentElement;
      return panel?.getBoundingClientRect().toJSON();
    })()`)
  }
  const rect = team => evaluate(`${trigger(team)}.getBoundingClientRect().toJSON()`)
  await size(800)
  await send('Page.navigate', { url: origin + '/viewer.html?mode=viewer&platform=web&anchor=video_overlay' })
  await until(() => evaluate('document.querySelectorAll("button").length === 2'), 'Viewer did not render both controls')
  for (const team of [1, 2]) {
    await move(400, 10)
    const icon = await rect(team)
    const iconX = icon.x + icon.width / 2
    const iconY = icon.y + icon.height / 2
    await move(iconX, iconY)
    await until(() => expanded(team), 'Hover did not open team ' + team)
    const panel = await panelRect(team)
    await move(panel.x + panel.width / 2, iconY)
    assert.ok(await expanded(team), 'Contiguous icon to panel must stay open')
    const stripY = Math.max(1, panel.y + 5)
    assert.ok(stripY < icon.y, 'Fixture must have a transparent strip above the icon')
    const targetId = await evaluate(`document.elementFromPoint(${iconX}, ${stripY})?.id`)
    assert.equal(targetId, 'underlying', 'Transparent strip must pass pointer input through')
    await move(iconX, stripY)
    await until(async () => !await expanded(team), 'Leaving both visible regions must close the panel')
    console.log('Team', team, 'contiguous hover, transparent hit target and exit passed')
  }
  for (const width of [320, 480, 800, 1280]) {
    await size(width)
    await move(width / 2, 10)
    const icon = await rect(1)
    await move(icon.x + icon.width / 2, icon.y + icon.height / 2)
    await until(() => expanded(1), 'Narrow viewport did not open team 1')
    const panel = await panelRect(1)
    assert.ok(Math.abs(panel.width - width * 0.2) <= 2,
      'Panel outer width ' + panel.width + ' exceeds the approximately 20% target at ' + width)
    const opposite = await rect(2)
    assert.ok(opposite.right <= width && opposite.left >= 0, 'Opposite control must stay visible')
    console.log('Viewport', width, 'panel width', panel.width)
    await move(width / 2, 10)
    await until(async () => !await expanded(1), 'Panel did not close')
  }
  socket.close()
  child.kill()
  await exited
} finally {
  socket?.close()
  if (child && child.exitCode === null && child.signalCode === null) {
    child.kill()
    await new Promise(resolve => child.once('exit', resolve))
  }
  await server.close()
  assert.ok(relative(tmpdir(), directory).startsWith('faceit-chromium-'))
  await rm(directory, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 })
}
