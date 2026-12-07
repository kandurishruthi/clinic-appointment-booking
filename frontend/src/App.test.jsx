import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import App from './App'

describe('authentication screen', () => {
  it('shows the CarePoint sign-in screen', () => {
    localStorage.clear()
    render(<App />)
    expect(screen.getByText(/Your health,/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeTruthy()
  })
})
