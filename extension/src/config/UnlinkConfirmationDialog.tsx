import { useEffect, useId, useRef } from 'react'
import type { ChannelLink } from './api'
import { StatusNotice } from './StatusNotice'
import styles from './UnlinkConfirmationDialog.module.css'

export function UnlinkConfirmationDialog({ profile, pending, onCancel, onConfirm }: {
  profile: ChannelLink; pending: boolean; onCancel(): void; onConfirm(): void
}) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const cancelRef = useRef<HTMLButtonElement>(null)
  const confirmRef = useRef<HTMLButtonElement>(null)
  const titleId = useId()
  const descriptionId = useId()

  useEffect(() => {
    const dialog = dialogRef.current
    if (!dialog) return
    if (typeof dialog.showModal === 'function') dialog.showModal()
    else dialog.setAttribute('open', '')
    cancelRef.current?.focus()
    return () => {
      if (typeof dialog.close === 'function' && dialog.open) dialog.close()
    }
  }, [])

  useEffect(() => { if (pending) dialogRef.current?.focus() }, [pending])

  return <dialog ref={dialogRef} className={styles.dialog} aria-modal="true"
    aria-labelledby={titleId} aria-describedby={descriptionId} tabIndex={-1}
    onCancel={event => { event.preventDefault(); if (!pending) onCancel() }}
    onKeyDown={event => {
      if (event.key === 'Escape') { event.preventDefault(); if (!pending) onCancel() }
      if (event.key === 'Tab') {
        if (pending) event.preventDefault()
        else if (event.shiftKey && document.activeElement === cancelRef.current) {
          event.preventDefault(); confirmRef.current?.focus()
        } else if (!event.shiftKey && document.activeElement === confirmRef.current) {
          event.preventDefault(); cancelRef.current?.focus()
        }
      }
    }}>
    <h2 id={titleId}>Unlink FACEIT profile?</h2>
    <strong>{profile.faceit_nickname}</strong>
    <p id={descriptionId}>This channel will have no selected FACEIT profile until you link one again.</p>
    {pending && <StatusNotice>Removing link…</StatusNotice>}
    <div className={styles.actions}>
      <button ref={cancelRef} disabled={pending} onClick={onCancel}>Cancel</button>
      <button ref={confirmRef} disabled={pending} onClick={onConfirm}>Unlink profile</button>
    </div>
  </dialog>
}
