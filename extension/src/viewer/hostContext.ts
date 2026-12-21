import { useEffect, useState } from 'react'
import { subscribeToTwitchAuthorization, type AuthorizationContext, type TwitchHelper } from '../shared/twitchAuthorization'

export type ViewerSurface = 'desktop' | 'mobile'
export type ViewerHostContext = {
  surface: ViewerSurface
  authorization: AuthorizationContext | null | undefined
  visible: boolean
  highlighted: boolean
}

const roles = ['viewer', 'moderator', 'broadcaster']

function supportedSurface(surface: ViewerSurface, search: string): boolean {
  const parameters = new URLSearchParams(search)
  const mode = parameters.get('mode')
  const platform = parameters.get('platform')
  const anchor = parameters.get('anchor')
  if (mode && mode !== 'viewer') return false
  if (surface === 'mobile') return !platform || platform === 'mobile'
  return (!platform || platform === 'web') && (!anchor || anchor === 'video_overlay')
}

export function subscribeViewerHost(
  helper: TwitchHelper | undefined,
  surface: ViewerSurface,
  onChange: (context: ViewerHostContext) => void,
  search = window.location.search,
): () => void {
  if (!helper || !supportedSurface(surface, search)) {
    onChange({ surface, authorization: null, visible: false, highlighted: false })
    return () => {}
  }

  let active = true
  let hostVisible = true
  let highlighted = false
  let authorization: AuthorizationContext | null | undefined
  const emit = () => {
    if (!active) return
    const visible = hostVisible && document.visibilityState !== 'hidden'
    onChange({ surface, authorization, visible, highlighted: visible && highlighted })
  }
  emit()
  const unsubscribe = subscribeToTwitchAuthorization(helper, (context) => {
    authorization = context && roles.includes(context.role) ? context : null
    emit()
  })
  try {
    helper.onVisibilityChanged?.((visible) => {
      if (!active) return
      hostVisible = visible === true
      if (!hostVisible) highlighted = false
      emit()
    })
    if (surface === 'desktop') {
      helper.onHighlightChanged?.((value) => {
        if (!active) return
        highlighted = value === true && hostVisible
        emit()
      })
    }
  } catch {
    hostVisible = false
    highlighted = false
    emit()
  }
  const onDocumentVisibility = () => {
    if (document.visibilityState === 'hidden') highlighted = false
    emit()
  }
  document.addEventListener('visibilitychange', onDocumentVisibility)
  return () => {
    active = false
    unsubscribe()
    document.removeEventListener('visibilitychange', onDocumentVisibility)
  }
}

export function useViewerHostContext(surface: ViewerSurface): ViewerHostContext {
  const [context, setContext] = useState<ViewerHostContext>({
    surface, authorization: undefined, visible: false, highlighted: false,
  })
  useEffect(() => subscribeViewerHost(window.Twitch?.ext, surface, setContext), [surface])
  return context
}
