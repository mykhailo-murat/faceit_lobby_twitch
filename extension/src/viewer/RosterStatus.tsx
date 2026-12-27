import { StatusNotice } from '../shared/ui/StatusNotice'
import type { ViewerHostContext } from './hostContext'
import type { RosterControllerState } from './useRosterController'
import type { StatsView } from './useStatsController'
import styles from './RosterStatus.module.css'

export function RosterStatus({ host, state, stats }: { host: ViewerHostContext; state: RosterControllerState; stats?: StatsView }) {
  if (stats && host.visible) {
    const loading = stats.publication?.state === 'loading'
    const demo = stats.publication?.state === 'published' && stats.publication.demo_expires_at_ms
    if (!loading && !demo && host.surface === 'desktop' && !host.highlighted) return null
    const message = demo ? 'Demo · Sample statistics' : loading ? 'Preparing team statistics…'
      : stats.error === 'access_denied' ? 'Roster access denied for this channel.'
      : stats.error === 'invalid_token' || stats.error === 'authorization_unavailable' || host.authorization === null
        ? 'Twitch authorization unavailable.'
      : stats.error && !stats.selected ? 'Statistics temporarily unavailable.'
      : !stats.publication && host.surface === 'mobile' ? 'Loading statistics…' : null
    if (!message) return null
    return <div className={host.surface === 'desktop' ? styles.desktop : styles.mobile}>
      <StatusNotice error={Boolean(stats.error)}>{message}</StatusNotice>
    </div>
  }
  if (!host.visible || (host.surface === 'desktop' && !host.highlighted)) return null
  let copy: string | undefined
  if (state.status === 'invalid_authorization') copy = 'Twitch authorization unavailable.'
  else if (state.status === 'denied') copy = 'Roster access denied for this channel.'
  else if (state.status === 'rate_limited') copy = 'Roster is temporarily unavailable. Retrying after the read limit clears.'
  else if (state.status === 'read_error') copy = 'Roster is temporarily unavailable.'
  else if (state.snapshot?.state === 'temporarily_unavailable') {
    copy = state.snapshot.roster
      ? 'FACEIT roster verification is temporarily unavailable. Last confirmed roster is still available.'
      : 'FACEIT roster is temporarily unavailable.'
  }
  if (!copy) return null
  return <div className={host.surface === 'desktop' ? styles.desktop : styles.mobile}>
    <StatusNotice error={!state.snapshot?.roster}>{copy}</StatusNotice>
  </div>
}
