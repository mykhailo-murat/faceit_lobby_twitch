import type { ReactNode } from 'react'
import '../styles/tokens.css'
import styles from './ExtensionView.module.css'

export function ExtensionView({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <main className={styles.view}>
      <h1>{title}</h1>
      {children}
    </main>
  )
}
