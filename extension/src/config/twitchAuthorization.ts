export type AuthorizationContext = {
  channelId: string
  role: string
  token: string
}

type TwitchAuthorization = { channelId: string; token: string }

export type TwitchHelper = {
  onAuthorized(callback: (authorization: TwitchAuthorization) => void): void
}

declare global {
  interface Window {
    Twitch?: { ext?: TwitchHelper }
  }
}

export function subscribeToTwitchAuthorization(
  helper: TwitchHelper | undefined,
  onChange: (context: AuthorizationContext | null) => void,
): () => void {
  let active = true
  if (!helper) {
    onChange(null)
    return () => { active = false }
  }
  helper.onAuthorized(({ channelId, token }) => {
    if (!active) return
    try {
      const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
      const claims: unknown = JSON.parse(atob(payload))
      if (!claims || typeof claims !== 'object' || !('role' in claims) ||
          !('channel_id' in claims) || typeof claims.role !== 'string' ||
          claims.channel_id !== channelId || !channelId || !token) {
        onChange(null)
        return
      }
      // These claims guide UI state only. Every API request verifies the signed token server-side.
      onChange({ channelId, token, role: claims.role })
    } catch {
      onChange(null)
    }
  })
  return () => { active = false }
}
