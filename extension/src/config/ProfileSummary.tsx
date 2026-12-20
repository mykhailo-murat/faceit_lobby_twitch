import type { Profile } from './api'
import styles from './ChannelConfiguration.module.css'

export function ProfileSummary({ profile }: { profile: Profile }) {
  return (
    <div className={styles.profileSummary}>
      <strong className={styles.nickname}>{profile.faceit_nickname}</strong>
      <a href={profile.faceit_profile_url} target="_blank" rel="noopener noreferrer">
        View FACEIT profile <span aria-hidden="true">↗</span>
      </a>
    </div>
  )
}
