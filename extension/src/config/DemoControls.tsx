import { useEffect, useState } from 'react'
import type { ChannelApi } from './api'
import type { AuthorizationContext } from './twitchAuthorization'
import { StatusNotice } from './StatusNotice'
import styles from './ChannelConfiguration.module.css'

type Props = { api: ChannelApi; authorization: AuthorizationContext }

export function DemoControls({ api, authorization }: Props) {
  const [expires, setExpires] = useState<number | null>(null)
  const [operation, setOperation] = useState<'GET' | 'PUT' | 'DELETE' | null>('GET')
  const [failed, setFailed] = useState(false)

  const { channelId, token, role } = authorization
  useEffect(() => {
    if (!operation) return
    let active = true
    api.demo({ channelId, token, role }, operation).then(value => {
      if (!active) return
      setExpires(value)
      setFailed(false)
    }).catch(() => {
      if (active) setFailed(true)
    }).finally(() => {
      if (active) setOperation(null)
    })
    return () => { active = false }
  }, [api, channelId, token, role, operation])

  useEffect(() => {
    if (!expires) return
    const timer = window.setTimeout(() => setExpires(null), Math.max(0, expires - Date.now()))
    return () => window.clearTimeout(timer)
  }, [expires])

  return <section className={styles.section} aria-label="Demo match">
    <h2>Demo match</h2>
    <p>Show sample teams and stats to viewers on this channel for 30 minutes. No FACEIT account is required.</p>
    {failed ? <StatusNotice error>Could not confirm the demo status. Check again before continuing.</StatusNotice>
      : expires && <StatusNotice>Demo active. Real match tracking continues in the background.</StatusNotice>}
    <button disabled={operation !== null} onClick={() => setOperation(failed ? 'GET' : expires ? 'DELETE' : 'PUT')}>
      {operation ? 'Checking demo…' : failed ? 'Check demo status' : expires ? 'End demo' : 'Start demo match'}
    </button>
  </section>
}
