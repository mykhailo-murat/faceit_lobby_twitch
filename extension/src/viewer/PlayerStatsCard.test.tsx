// @vitest-environment jsdom
import { render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import { PlayerStatsCard } from './PlayerStatsCard'
import { card } from './statsApi.test'

it('shows verified zeros, missing values, linked identity and a CS2-only total', () => {
  render(<PlayerStatsCard player={{ ...card, recent: [...card.recent] }} linked />)
  expect(screen.getByText('Linked player')).toBeTruthy()
  expect(screen.getByText('Matches (CS2)')).toBeTruthy()
  expect(screen.getByText('DUS')).toBeTruthy()
  expect(screen.getByText('0 %')).toBeTruthy()
  expect(screen.getAllByText('—').length).toBeGreaterThan(0)
})
