export type AuthorizationContext = {
  channelId: string
  role: string
  token: string
  expiresAt?: number
}

type TwitchAuthorization = { channelId: string; token: string }

export type TwitchHelper = {
  onAuthorized(callback: (authorization: TwitchAuthorization) => void): void
  onVisibilityChanged?(callback: (visible: boolean, context?: unknown) => void): void
  onHighlightChanged?(callback: (highlighted: boolean) => void): void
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
  if (typeof helper?.onAuthorized !== 'function') {
    onChange(null)
    return () => { active = false }
  }
  try {
    helper.onAuthorized((authorization) => {
      if (!active) return
      try {
        const { channelId, token } = authorization
        if (typeof channelId !== 'string' || !channelId.trim() || typeof token !== 'string') {
          onChange(null)
          return
        }
        const segments = token.split('.')
        if (segments.length !== 3 || segments.some((part) => !part)) {
          onChange(null)
          return
        }
        const payload = segments[1].replace(/-/g, '+').replace(/_/g, '/')
        const bytes = Uint8Array.from(atob(payload), (character) => character.charCodeAt(0))
        const claims: unknown = JSON.parse(new TextDecoder().decode(bytes))
        if (!claims || typeof claims !== 'object' || !('role' in claims) ||
            !('channel_id' in claims) || typeof claims.role !== 'string' ||
            claims.channel_id !== channelId) {
          onChange(null)
          return
        }
        const expiresAt = 'exp' in claims && typeof claims.exp === 'number' ? claims.exp * 1000 : undefined
        if ('exp' in claims && (expiresAt === undefined || !Number.isFinite(expiresAt) || expiresAt <= Date.now())) {
          onChange(null)
          return
        }
        onChange({ channelId, token, role: claims.role, ...(expiresAt === undefined ? {} : { expiresAt }) })
      } catch {
        onChange(null)
      }
    })
  } catch {
    onChange(null)
  }
  return () => { active = false }
}
