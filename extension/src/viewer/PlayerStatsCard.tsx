import type { Metric, PlayerCard } from './statsApi'
import styles from './PlayerStatsCard.module.css'

function value(sample: Metric, digits = 2, percent = false, signed = false) {
  if (sample.value === null) return '—'
  const prefix = signed && sample.value > 0 ? '+' : ''
  return prefix + sample.value.toFixed(digits).replace('.', ',') + (percent ? ' %' : '')
}

function flag(country: string | null) {
  if (!country || !/^[a-z]{2}$/i.test(country)) return '—'
  return [...country.toUpperCase()].map(c => String.fromCodePoint(127397 + c.charCodeAt(0))).join('')
}

export function PlayerStatsCard({ player, linked }: { player: PlayerCard; linked: boolean }) {
  const { metrics: m, lifetime: { cs2, csgo } } = player
  const total = cs2 === null ? null : cs2 + (csgo ?? 0)
  const kda = [m.kills, m.deaths, m.assists]
  const strip = [
    ['Wins', value(m.wins, 0, true), m.wins.count],
    ['Rating', value(m.rating), m.rating.count],
    ['Swing', value(m.swing, 2, true, true), m.swing.count],
    ['K/D/A', kda.map(x => value(x, 0)).join('/'), kda.map(x => x.count ?? '—').join('/')],
    ['K/D', value(m.kd), m.kd.count], ['K/R', value(m.kr), m.kr.count], ['ADR', value(m.adr, 1), m.adr.count],
  ]
  return <article className={linked ? styles.linked : styles.card} aria-label={player.nickname}>
    <div className={styles.profile}>
      {player.avatar_url?.startsWith('https://') ? <img src={player.avatar_url} alt="" referrerPolicy="no-referrer" />
        : <span className={styles.avatar}>—</span>}
      <span aria-label={player.country ?? 'Country unavailable'} role="img">{flag(player.country)}</span>
      <strong>{player.nickname}</strong>
      {linked && <span className={styles.marker}>Linked player</span>}
      <span>Elo {player.elo ?? '—'}</span><span>Level {player.skill_level ?? '—'}</span>
    </div>
    <div className={styles.maps}>
      <small>Last 30 days</small>
      {player.maps.map(map => <div key={map.map_id}>
        <b>{map.short_name}</b> {map.matches ?? '—'} {value(map.rating)}
        <small aria-label="Rating sample size"> ({map.rating.count ?? '—'})</small>
      </div>)}
    </div>
    <div className={styles.summary}>
      <div className={styles.total}>
        <strong>{total === null ? '—' : String(total).replace(/\B(?=(\d{3})+(?!\d))/g, ' ')}</strong>
        <small>{cs2 !== null && csgo === null ? 'Matches (CS2)' : 'Matches'}</small>
      </div>
      <div>
        <div className={styles.heading}>
          <small>Last 30 matches</small>
          <span aria-label="Recent results">{player.recent.length ? player.recent.map((r, i) =>
            <b key={i} className={r === 'W' ? styles.win : r === 'L' ? styles.loss : undefined}>{r ?? '—'}</b>) : '—'}</span>
        </div>
        <div className={styles.strip}>
          {strip.map(([label, metric, count]) => <div key={label}>
            <strong>{metric}</strong><small>{label}</small><small aria-label="Contributing matches">n {count ?? '—'}</small>
          </div>)}
        </div>
      </div>
    </div>
  </article>
}
