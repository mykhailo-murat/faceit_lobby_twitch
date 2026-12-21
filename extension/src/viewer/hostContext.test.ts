// @vitest-environment jsdom
import { expect, test, vi } from 'vitest'
import * as Host from './hostContext'
import type { TwitchHelper } from '../config/twitchAuthorization'

test('host context keeps auth pending, tracks visibility and native highlight', () => {
  expect(Host, 'Viewer host context module missing').toBeDefined()
  expect(Host.subscribeViewerHost).toBeTypeOf('function')
  let auth: Parameters<TwitchHelper['onAuthorized']>[0] | undefined
  let visible: ((value: boolean) => void) | undefined
  let highlight: ((value: boolean) => void) | undefined
  const helper = {
    onAuthorized: (cb: NonNullable<typeof auth>) => { auth = cb },
    onVisibilityChanged: (cb: NonNullable<typeof visible>) => { visible = cb },
    onHighlightChanged: (cb: NonNullable<typeof highlight>) => { highlight = cb },
  }
  const updates: Host.ViewerHostContext[] = []
  const dispose = Host.subscribeViewerHost(helper, 'desktop', (value) => updates.push(value), '')
  expect(updates.at(-1)?.authorization).toBeUndefined()
  const token = 'x.' + btoa(JSON.stringify({ channel_id: 'a', role: 'viewer' })) + '.x'
  auth?.({ channelId: 'a', token })
  expect(updates.at(-1)?.authorization?.token).toBe(token)
  highlight?.(true)
  expect(updates.at(-1)?.highlighted).toBe(true)
  visible?.(false)
  expect(updates.at(-1)?.visible).toBe(false)
  expect(updates.at(-1)?.highlighted).toBe(false)
  visible?.(true)
  expect(updates.at(-1)?.visible).toBe(true)
  dispose()
  const count = updates.length
  visible?.(false)
  expect(updates).toHaveLength(count)
})

test('unsupported desktop context and missing helper fail closed', () => {
  const handler = vi.fn()
  Host.subscribeViewerHost(undefined, 'desktop', handler, '?platform=mobile')()
  expect(handler).toHaveBeenLastCalledWith({
    surface: 'desktop', authorization: null, visible: false, highlighted: false,
  })
  const helper = { onAuthorized: vi.fn(), onHighlightChanged: vi.fn() }
  Host.subscribeViewerHost(helper, 'mobile', handler, '?platform=mobile')()
  expect(helper.onHighlightChanged).not.toHaveBeenCalled()
})
