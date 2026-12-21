import type { ReactNode } from 'react'
import '../styles/tokens.css'
import styles from './ExtensionView.module.css'

export function ExtensionView({ title, children, fill = false }: { title: string; children?: ReactNode; fill?: boolean }) {
  return (
    <main className={fill ? styles.view + ' ' + styles.fill : styles.view}>
      <h1>{title}</h1>
      {children}
    </main>
  )
}
