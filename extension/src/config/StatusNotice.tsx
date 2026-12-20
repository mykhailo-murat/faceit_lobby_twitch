import type { ReactNode } from 'react'
import styles from './ChannelConfiguration.module.css'

export function StatusNotice({ children, error = false, id }: {
  children: ReactNode; error?: boolean; id?: string
}) {
  return <p id={id} className={error ? styles.error : styles.notice} role={error ? 'alert' : 'status'}>{children}</p>
}
