import type { RosterTeam } from './api'
import { teamName } from './TeamRosterList'
import styles from './DesktopRosterOverlay.module.css'

export function TeamEdgeTrigger({ team, expanded, panelId, onOpen }: {
  team: RosterTeam; expanded: boolean; panelId: string; onOpen: () => void
}) {
  return <button type="button" className={styles.trigger}
    aria-label={'Show ' + teamName(team) + ' roster'}
    aria-expanded={expanded} aria-controls={expanded ? panelId : undefined}
    onFocus={onOpen} onClick={onOpen}>
    <span aria-hidden="true">{team.team_position}</span>
  </button>
}
