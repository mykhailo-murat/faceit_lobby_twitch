import { StatusNotice } from '../shared/ui/StatusNotice'
import { PlayerStatsCard } from './PlayerStatsCard'
import type { StatsView } from './useStatsController'
import type { RosterTeam } from './api'
import styles from './TeamRosterList.module.css'

export function teamName(team: Pick<RosterTeam, 'team_name' | 'team_position'>): string {
  return team.team_name ?? 'Team ' + team.team_position
}

export function StatsRosterList({ view, id }: { view: StatsView; id: string }) {
  const team = view.publication?.state === 'published'
    ? view.publication.teams.find(item => item.team_position === view.selected) : undefined
  if (!team) return null
  return <section id={id} className={styles.list} aria-label={teamName(team) + ' roster'}>
    <h2>{view.publication?.state === 'published' && view.publication.demo_expires_at_ms ? 'Demo · ' : ''}
      {teamName(team)}</h2>
    {view.error && <StatusNotice error>Statistics temporarily unavailable.</StatusNotice>}
    {view.team ? <ol className={styles.cards}>
      {view.team.players.map(player => <li key={player.faceit_player_id}>
        <PlayerStatsCard player={player} linked={view.team?.linked_faceit_player_id === player.faceit_player_id} />
      </li>)}
    </ol> : !view.error && <>
      <StatusNotice>Loading statistics…</StatusNotice>
      <ol className={styles.cards} aria-hidden="true">
        {[1, 2, 3, 4, 5].map(i => <li key={i} className={styles.placeholder} />)}
      </ol>
    </>}
  </section>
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
