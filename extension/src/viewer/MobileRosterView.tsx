import { useId, useLayoutEffect, useRef, useState } from 'react'
import { ExtensionView } from '../shared/ui/ExtensionView'
import { StatusNotice } from '../shared/ui/StatusNotice'
import type { RosterTeam } from './api'
import type { ViewerHostContext } from './hostContext'
import type { RosterControllerState } from './useRosterController'
import { TeamRosterList, teamName } from './TeamRosterList'
import { RosterStatus } from './RosterStatus'
import styles from './MobileRosterView.module.css'

type Position = RosterTeam['team_position']
const ordinaryCopy = {
  unconfigured: 'No FACEIT profile linked.',
  no_match: 'No current match.',
  preparing: 'Waiting for gameplay.',
  invalid_roster: 'No eligible roster.',
} as const

export function MobileRosterView({ host, state }: { host: ViewerHostContext; state: RosterControllerState }) {
  const [selection, setSelection] = useState<{ position: Position; revision: number } | null>(null)
  const panelId = useId()
  const selectors = useRef(new Map<Position, HTMLButtonElement>())
  const roster = host.authorization ? state.snapshot?.roster : null
  const selected = selection?.revision === state.revision
    ? roster?.teams.find(team => team.team_position === selection.position) : undefined

  useLayoutEffect(() => {
    if (!host.visible) setSelection(null)
  }, [host.visible])

  function dismiss() {
    if (selected) selectors.current.get(selected.team_position)?.focus()
    setSelection(null)
  }

  if (!host.visible) return null
  const current = state.snapshot?.state
  return <ExtensionView title="FACEIT teams" fill>
    <div className={styles.content}>
      <RosterStatus host={host} state={state} />
      {state.status === 'pending' && <StatusNotice>
        {host.authorization === undefined ? 'Checking Twitch authorization…' : 'Loading roster…'}
      </StatusNotice>}
      {current && Object.hasOwn(ordinaryCopy, current) &&
        <StatusNotice>{ordinaryCopy[current as keyof typeof ordinaryCopy]}</StatusNotice>}
      {roster && <>
        <div className={styles.selectors}>
          {roster.teams.map(team => {
            const expanded = selected?.team_position === team.team_position
            return <button key={team.team_position} type="button"
              ref={node => {
                if (node) selectors.current.set(team.team_position, node)
                else selectors.current.delete(team.team_position)
              }}
              aria-expanded={expanded} aria-controls={expanded ? panelId : undefined}
              onClick={() => setSelection(expanded ? null : {
                position: team.team_position, revision: state.revision,
              })}>
              {teamName(team)}
            </button>
          })}
        </div>
        {selected && <div className={styles.expanded}>
          <TeamRosterList team={selected} linkedPlayerId={roster.linked_faceit_player_id} id={panelId} />
          <button type="button" className={styles.dismiss} onClick={dismiss}>Close team list</button>
        </div>}
      </>}
    </div>
  </ExtensionView>
}
