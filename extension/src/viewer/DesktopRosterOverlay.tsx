import { useId, useRef, useState, type PointerEvent } from 'react'
import type { RosterTeam } from './api'
import type { ViewerHostContext } from './hostContext'
import type { RosterControllerState } from './useRosterController'
import { TeamEdgeTrigger } from './TeamEdgeTrigger'
import { TeamRosterList } from './TeamRosterList'
import { RosterStatus } from './RosterStatus'
import styles from './DesktopRosterOverlay.module.css'

type Position = RosterTeam['team_position']

export function DesktopRosterOverlay({ host, state }: { host: ViewerHostContext; state: RosterControllerState }) {
  const [selection, setSelection] = useState<{ position: Position; revision: number } | null>(null)
  const pointer = useRef<{ x: number; y: number; revision: number } | null>(null)
  const prefix = useId()
  const roster = state.snapshot?.roster
  const selected = selection?.revision === state.revision ? selection.position : null
  const open = (position: Position) => setSelection({ position, revision: state.revision })
  const close = (position: Position) => setSelection(current => current?.position === position ? null : current)

  function hover(event: PointerEvent, position: Position) {
    if (event.pointerType === 'touch') return
    if (pointer.current && pointer.current.revision !== state.revision &&
        pointer.current.x === event.clientX && pointer.current.y === event.clientY) return
    pointer.current = { x: event.clientX, y: event.clientY, revision: state.revision }
    open(position)
  }

  if (!host.visible) return null
  return <main className={styles.overlay} aria-label="FACEIT teams">
    {roster && host.authorization && roster.teams.map(team => {
      const position = team.team_position
      const panelId = prefix + '-' + position
      const expanded = selected === position
      return <div key={position} className={position === 1 ? styles.left : styles.right}
        onPointerEnter={event => hover(event, position)}
        onPointerMove={event => hover(event, position)}
        onPointerLeave={() => { pointer.current = null; close(position) }}
        onBlur={event => {
          if (!event.currentTarget.contains(event.relatedTarget as Node | null)) close(position)
        }}
        onKeyDown={event => {
          if (event.key === 'Escape') {
            event.preventDefault()
            close(position)
          }
        }}>
        <TeamEdgeTrigger team={team} expanded={expanded} panelId={panelId} onOpen={() => open(position)} />
        {expanded && <div className={styles.panel} tabIndex={0}>
          <TeamRosterList team={team} linkedPlayerId={roster.linked_faceit_player_id} id={panelId} />
        </div>}
      </div>
    })}
    <RosterStatus host={host} state={state} />
  </main>
}
