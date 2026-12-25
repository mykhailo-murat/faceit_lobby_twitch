import type { RosterTeam } from './api'
import styles from './TeamRosterList.module.css'

export function teamName(team: RosterTeam): string {
  return team.team_name ?? 'Team ' + team.team_position
}

export function TeamRosterList({ team, linkedPlayerId, id }: {
  team: RosterTeam; linkedPlayerId: string; id?: string
}) {
  return <section id={id} className={styles.list} aria-label={teamName(team) + ' roster'}>
    <h2>{teamName(team)}</h2>
    <ol>
      {team.players.map(player => {
        const linked = player.faceit_player_id === linkedPlayerId
        return <li key={player.faceit_player_id} className={linked ? styles.linked : undefined}>
          <span>{player.nickname}</span>
          {linked && <span className={styles.cue}>Linked player</span>}
        </li>
      })}
    </ol>
  </section>
}
