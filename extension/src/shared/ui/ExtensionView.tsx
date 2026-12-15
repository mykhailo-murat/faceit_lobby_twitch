import '../styles/tokens.css'
import styles from './ExtensionView.module.css'

export function ExtensionView({ title }: { title: string }) {
  return (
    <main className={styles.view}>
      <h1>{title}</h1>
    </main>
  )
}
