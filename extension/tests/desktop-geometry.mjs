import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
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
const context = { faceit_match_id: 'geometry', generation: 1, link_token: 'fixture' }
const publication = { ...context, state: 'published',
  teams: roster.roster.teams.map(({ team_position, team_name }) => ({ team_position, team_name })) }
const sample = { count: 30, value: 1.66 }
const teams = roster.roster.teams.map(team => ({ ...context, team_position: team.team_position,
  gameplay_started_at: 42, linked_faceit_player_id: team.team_position === 1 ? 'p1-0' : null,
  players: team.players.map(player => ({ ...player, avatar_url: null, country: 'ua', elo: 1500,
    skill_level: 7, recent: ['W', 'L', 'D', null, 'W'], lifetime: { cs2: 100, csgo: null },
    maps: ['DUS', 'INF', 'ANC', 'CAC', 'MIR', 'NUK', 'ANU', 'VER'].map(short_name =>
      ({ map_id: short_name, short_name, matches: 30, rating: sample })),
    metrics: Object.fromEntries(['wins', 'rating', 'swing', 'kills', 'deaths', 'assists', 'kd', 'kr', 'adr']
      .map(name => [name, { ...sample, value: ({ wins: 70, kills: 23, deaths: 14, assists: 4, swing: 6.51, adr: 111.7 })[name] ?? 1.66 }])) })),
}))
const auth = 'fixture.' + Buffer.from(JSON.stringify({ role: 'viewer', channel_id: 'geometry', exp: Math.floor(Date.now() / 1000) + 3600 })).toString('base64url') + '.signature'
const helper = `<script>
window.Twitch = { ext: { onAuthorized(callback) {
  queueMicrotask(() => callback({ channelId: 'geometry', token: ${JSON.stringify(auth)} }))
} } };
const originalFetch = window.fetch;
window.fetch = (input, options) => {
  const path = String(input);
  if (path.includes('/historical-team-stats')) {
    const teams = ${JSON.stringify(teams)};
    if (window.parent.newMatch && !path.includes('/teams/')) {
      return Promise.resolve(Response.json({ ...${JSON.stringify(context)}, generation: 2, state: 'loading' }));
    }
    return Promise.resolve(Response.json(path.includes('/teams/1') ? teams[0] :
      path.includes('/teams/2') ? teams[1] : ${JSON.stringify(publication)}));
  }
  return originalFetch(input, options);
};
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
  async function capture(name) {
    if (!process.env.STATS_SCREENSHOT_DIR) return
    const screenshot = await send('Page.captureScreenshot', { format: 'png' })
    await writeFile(join(process.env.STATS_SCREENSHOT_DIR, name + '.png'), Buffer.from(screenshot.data, 'base64'))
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
    await until(() => evaluate('document.querySelectorAll("article").length === 5'), 'Missing cards')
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
    await move(width - 5, 10)
    const icon = await rect(1)
    await move(icon.x + icon.width / 2, icon.y + icon.height / 2)
    await until(() => expanded(1), 'Narrow viewport did not open team 1')
    const panel = await panelRect(1)
    assert.ok(Math.abs(panel.width - width * 0.4) <= 2,
      'Panel outer width ' + panel.width + ' exceeds the approximately 40% target at ' + width)
    await until(() => evaluate('document.querySelectorAll("article").length === 5'), 'Desktop cards unavailable')
    const clipped = await evaluate(`Array.from(document.querySelectorAll('article strong, article small, article b'))
      .filter(node => {
        const range = document.createRange()
        range.selectNodeContents(node)
        const text = range.getBoundingClientRect()
        const card = node.closest('article').getBoundingClientRect()
        return text.right > card.right + 1 || text.left < card.left - 1
      }).map(node => node.textContent)`)
    assert.deepEqual(clipped, [], 'Clipped card values at ' + width)
    if (width === 1280) await capture('desktop')
    const opposite = await rect(2)
    assert.ok(opposite.right <= width && opposite.left >= 0, 'Opposite control must stay visible')
    console.log('Viewport', width, 'panel width', panel.width)
    await move(width - 5, 10)
    await until(async () => !await expanded(1), 'Panel did not close')
  }
  await size(390, 844)
  await send('Page.navigate', { url: origin + '/mobile.html?mode=viewer&platform=mobile' })
  await until(() => evaluate('document.querySelectorAll("button").length === 2'), 'Mobile controls unavailable')
  await evaluate('document.querySelector("button").click()')
  await until(() => evaluate('document.querySelectorAll("article").length === 5'), 'Mobile cards unavailable')
  await capture('mobile')
  await evaluate('document.querySelectorAll("article")[4]?.scrollIntoView()')
  await evaluate('document.querySelectorAll("button")[1].click()')
  await until(() => evaluate('document.querySelectorAll("article").length === 5 && !document.body.innerText.includes("Linked player")'), 'Switch failed')
  console.log('Mobile five-card view and team switch passed')
  await send('Page.navigate', { url: origin + '/mobile.html?mode=viewer&platform=mobile' })
  await until(() => evaluate('document.querySelectorAll("button").length === 2'), 'Host unavailable')
  await evaluate(`(() => {
    document.body.replaceChildren()
    for (let i = 0; i < 10; i++) {
      const frame = document.createElement('iframe')
      frame.src = i < 5 ? '/viewer.html?mode=viewer&platform=web&anchor=video_overlay' : '/mobile.html?mode=viewer&platform=mobile'
      frame.width = i < 5 ? 1280 : 390
      frame.height = 720
      document.body.append(frame)
    }
  })()`)
  await until(() => evaluate('Array.from(frames).every(f => f.document.querySelectorAll("button").length === 2)'),
    'Ten viewers did not initialize')
  const measure = async (action, check) => {
    const values = await send('Runtime.evaluate', { expression: `Promise.all(Array.from(frames, f => new Promise(resolve => {
      const start = performance.now()
      const doc = f.document
      const timeout = setTimeout(() => resolve(12000), 11000)
      const observer = new MutationObserver(() => {
        if (${check}) { clearTimeout(timeout); observer.disconnect(); resolve(performance.now() - start) }
      })
      observer.observe(doc.body, { childList: true, subtree: true })
      ${action}
    })))`, awaitPromise: true, returnByValue: true, timeout: 10000 })
    return values.result.value.sort((a, b) => a - b)[9]
  }
  const open = 'doc.querySelector("button").click()'
  const closed = '!doc.querySelector("article")'
  const opened = 'doc.querySelectorAll("article").length === 5'
  const opening = await measure(open, opened)
  const closing = await measure('if (f.location.pathname.includes("mobile")) doc.querySelector("button[aria-expanded=true]").click(); else doc.querySelector("button").dispatchEvent(new KeyboardEvent("keydown", {key:"Escape", bubbles:true}))', closed)
  await measure(open, opened)
  const changed = await measure('window.newMatch = true', closed)
  console.log('Ten sessions p95 ms', { opening, closing, changed })
  assert.ok(opening <= 500 && closing <= 500 && changed <= 10000)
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
