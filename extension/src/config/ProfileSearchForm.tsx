import { useId, type FormEvent, type RefObject } from 'react'
import { StatusNotice } from './StatusNotice'
import styles from './ProfileSearchForm.module.css'

export function ProfileSearchForm({ nickname, onChange, onSearch, error, pending, disabled, retryBlocked,
  inputRef }: {
  nickname: string; onChange(value: string): void; onSearch(): void; error: string;
  pending: boolean; disabled: boolean; retryBlocked: boolean; inputRef: RefObject<HTMLInputElement | null>
}) {
  const inputId = useId()
  const errorId = useId()
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!pending && !disabled && !retryBlocked) onSearch()
  }
  return (
    <form className={styles.form} onSubmit={submit} aria-busy={pending}>
      <label htmlFor={inputId}>FACEIT nickname</label>
      <div className={styles.controls}>
        <input id={inputId} ref={inputRef} value={nickname} disabled={disabled}
          onChange={event => onChange(event.target.value)} autoComplete="off"
          aria-invalid={Boolean(error)} aria-describedby={error ? errorId : undefined} />
        <button type="submit" disabled={disabled || pending || retryBlocked}>Search</button>
      </div>
      {pending && <StatusNotice>Checking FACEIT…</StatusNotice>}
      {error && <StatusNotice error id={errorId}>{error}</StatusNotice>}
    </form>
  )
}
