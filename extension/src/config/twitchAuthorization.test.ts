import { expect, test } from 'vitest'
import { subscribeToTwitchAuthorization, type TwitchHelper, type AuthorizationContext } from './twitchAuthorization'

test('normalizes current callback context and token refresh in memory', () => {
  let callback: Parameters<TwitchHelper['onAuthorized']>[0] | undefined
  const helper: TwitchHelper = { onAuthorized: (handler) => { callback = handler } }
  const contexts: (AuthorizationContext | null)[] = []
  const unsubscribe = subscribeToTwitchAuthorization(helper, (context) => contexts.push(context))
  const token = (channel: string, role: string) => 'x.' + btoa(JSON.stringify({ channel_id: channel, role })) + '.x'
  callback?.({ channelId: 'a', token: token('a', 'broadcaster') })
  callback?.({ channelId: 'a', token: token('a', 'viewer') })
  callback?.({ channelId: 'b', token: token('a', 'broadcaster') })
  expect(contexts.map((context) => context?.role ?? null)).toEqual(['broadcaster', 'viewer', null])
  unsubscribe()
  callback?.({ channelId: 'a', token: token('a', 'broadcaster') })
  expect(contexts).toHaveLength(3)
})
