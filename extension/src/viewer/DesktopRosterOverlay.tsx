import { useId, useRef, useState, type PointerEvent } from 'react'
import type { RosterTeam } from './api'
import type { ViewerHostContext } from './hostContext'
import type { RosterControllerState } from './useRosterController'
import { TeamEdgeTrigger } from './TeamEdgeTrigger'
import { TeamRosterList } from './TeamRosterList'
import type { StatsView } from './useStatsController'
import { StatsRosterList } from './TeamRosterList'
import { RosterStatus } from './RosterStatus'
import styles from './DesktopRosterOverlay.module.css'

type Position = RosterTeam['team_position']

export function DesktopRosterOverlay({ host, stats, state = { status: 'ready', revision: 0, snapshot: null } }: {
  host: ViewerHostContext; state?: RosterControllerState; stats?: StatsView
}) {
  const [selection, setSelection] = useState<{ position: Position; revision: number } | null>(null)
  const pointer = useRef<{ x: number; y: number; revision: number } | null>(null)
  const prefix = useId()
  const published = stats?.publication?.state === 'published' ? stats.publication : null
  const roster = state.snapshot?.roster
  const revision = stats?.revision ?? state.revision
  const selected = stats ? stats.selected : selection?.revision === revision ? selection.position : null
  const open = (position: Position) => stats ? stats.select(position) : setSelection({ position, revision })
  const close = (position: Position) => {
    if (stats) {
      if (selected === position) stats.select(null)
    } else setSelection(current => current?.position === position ? null : current)
  }

  function hover(event: PointerEvent, position: Position) {
    if (event.pointerType === 'touch') return
    if (pointer.current && pointer.current.revision !== revision &&
        pointer.current.x === event.clientX && pointer.current.y === event.clientY) return
    pointer.current = { x: event.clientX, y: event.clientY, revision }
    open(position)
  }

  if (!host.visible) return null
  return <main className={styles.overlay} aria-label="FACEIT teams">
    {host.authorization && (published ?? roster)?.teams.map(team => {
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
        {expanded && <div className={stats ? styles.statsPanel : styles.panel} tabIndex={0}>
          {stats ? <StatsRosterList view={stats} id={panelId} /> :
            <TeamRosterList team={team as RosterTeam} linkedPlayerId={roster!.linked_faceit_player_id} id={panelId} />}
        </div>}
      </div>
    })}
    <RosterStatus host={host} state={state} stats={stats} />
  </main>
}
